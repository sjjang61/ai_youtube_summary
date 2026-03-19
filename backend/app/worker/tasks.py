import asyncio
import logging
from datetime import datetime, timedelta

from sqlalchemy import select as sa_select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

from app.worker.celery_app import celery_app
from app.services.youtube import fetch_transcript
from app.services.llm import summarize
from app.models.summary import Summary, SummaryStatus
from app.models.scene import Scene
from app.config import settings

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# 공통 헬퍼
# ─────────────────────────────────────────────────────────────────────────────

def _make_engine():
    """NullPool 엔진 생성 — asyncio.run()마다 새 이벤트 루프를 사용하는 Celery
    prefork 환경에서 커넥션 풀 재사용으로 인한 'Future attached to a different loop'
    오류를 방지한다."""
    return create_async_engine(settings.database_url, poolclass=NullPool)


# ─────────────────────────────────────────────────────────────────────────────
# 태스크 1: 영상 요약
# ─────────────────────────────────────────────────────────────────────────────

@celery_app.task(bind=True, max_retries=0)
def summarize_video_task(self, summary_id: int, video_id: str):
    """영상 요약 비동기 태스크"""
    asyncio.run(_run_summarize(summary_id, video_id))


async def _run_summarize(summary_id: int, video_id: str):
    engine = _make_engine()
    AsyncSession = async_sessionmaker(engine, expire_on_commit=False)

    try:
        async with AsyncSession() as db:
            summary = await db.get(Summary, summary_id)
            if not summary:
                return

            try:
                summary.status = SummaryStatus.processing
                await db.commit()

                # 자막 수집
                transcript, language = fetch_transcript(video_id)

                # 자막 길이 제한
                full_text = " ".join(item["text"] for item in transcript)
                if len(full_text) > settings.max_transcript_chars:
                    ratio = settings.max_transcript_chars / len(full_text)
                    transcript = transcript[: int(len(transcript) * ratio)]

                # LLM 요약 (최대 3회 재시도)
                result: dict | None = None
                last_err: Exception | None = None
                for attempt in range(4):
                    try:
                        result = summarize(transcript, settings.summary_chunk_minutes, language)
                        break
                    except ValueError:
                        raise
                    except Exception as e:
                        last_err = e
                        if attempt < 3:
                            await asyncio.sleep(min(2 ** attempt, 60))

                if result is None:
                    raise last_err  # type: ignore[misc]

                # 언어 정보 업데이트
                from app.models.video import Video as VideoModel
                vid_result = await db.execute(
                    sa_select(VideoModel).where(VideoModel.video_id == video_id)
                )
                video_row = vid_result.scalar_one_or_none()
                if video_row:
                    video_row.language = language

                summary.overall_summary = result["overall_summary"]
                summary.report_summary = result.get("report_summary")
                summary.status = SummaryStatus.completed

                for i, scene_data in enumerate(result["scenes"]):
                    db.add(Scene(
                        summary_id=summary_id,
                        start_seconds=scene_data["start_seconds"],
                        timestamp_label=scene_data["timestamp_label"],
                        title=scene_data["title"],
                        summary=scene_data["summary"],
                        key_quote=scene_data.get("key_quote"),
                        scene_order=i,
                    ))

                await db.commit()

            except Exception as e:
                try:
                    summary.status = SummaryStatus.failed
                    summary.error_message = str(e)
                    await db.commit()
                except Exception:
                    pass

    finally:
        await engine.dispose()


# ─────────────────────────────────────────────────────────────────────────────
# 태스크 2: 관심 채널 신규 영상 자동 감지 (Celery Beat 1분마다 호출)
# ─────────────────────────────────────────────────────────────────────────────

@celery_app.task(bind=True, max_retries=0)
def process_channel_task(self, channel_id: int):
    """특정 채널의 신규 영상을 즉시 감지하고 요약을 발행한다 (강제 실행용)."""
    asyncio.run(_run_process_single_channel(channel_id))


async def _run_process_single_channel(channel_id: int):
    from app.models.channel import Channel

    engine = _make_engine()
    AsyncSession = async_sessionmaker(engine, expire_on_commit=False)
    now = datetime.utcnow()

    try:
        async with AsyncSession() as db:
            channel = await db.get(Channel, channel_id)
            if not channel:
                logger.error(f"[강제실행] channel_id={channel_id} 채널 없음")
                return
            try:
                await _process_channel(db, channel, now)
            except Exception as e:
                logger.error(f"[강제실행] channel_id={channel_id} 오류: {e}")
    finally:
        await engine.dispose()


@celery_app.task
def check_channels_task():
    """next_check_at이 현재 시각 이하인 활성 채널을 순회해 신규 영상을 감지하고 요약을 발행한다."""
    asyncio.run(_run_check_channels())


async def _run_check_channels():
    from app.models.channel import Channel
    from app.models.video import Video as VideoModel
    from app.services.channel import fetch_latest_video_ids
    from app.services.youtube import fetch_metadata

    engine = _make_engine()
    AsyncSession = async_sessionmaker(engine, expire_on_commit=False)
    now = datetime.utcnow()

    try:
        async with AsyncSession() as db:
            result = await db.execute(
                sa_select(Channel).where(
                    Channel.is_active == True,  # noqa: E712
                    Channel.next_check_at <= now,
                )
            )
            channels = result.scalars().all()

            for channel in channels:
                try:
                    await _process_channel(db, channel, now)
                except Exception as e:
                    logger.error(f"[채널체크] channel_id={channel.channel_id} 오류: {e}")

    finally:
        await engine.dispose()


async def _process_channel(db, channel, now: datetime):
    """채널의 최신 영상을 확인하고 미요약 영상에 대해 summarize_video_task를 발행한다."""
    from app.models.video import Video as VideoModel
    from app.services.channel import fetch_latest_video_ids
    from app.services.youtube import fetch_metadata

    logger.info(f"[채널체크] 시작: {channel.name} ({channel.channel_id})")

    # channel.url은 채널 홈 URL(@handle 등)일 수 있어 yt-dlp flat 추출 시
    # 탭 구조(동영상/Shorts/재생목록)를 반환해 실제 영상 ID를 얻지 못한다.
    # channel_id로 Videos 탭 URL을 직접 구성해 정확한 영상 목록을 수집한다.
    videos_url = f"https://www.youtube.com/channel/{channel.channel_id}/videos"

    try:
        video_entries = fetch_latest_video_ids(videos_url, max_videos=10)
    except Exception as e:
        logger.warning(f"[채널체크] 영상 목록 수집 실패 ({channel.channel_id}): {e}")
        video_entries = []

    logger.info(f"[채널체크] 영상 {len(video_entries)}개 수집 (collect_since={channel.collect_since})")

    new_count = 0
    for entry in video_entries:
        video_id = entry["video_id"]

        # collect_since 필터: 업로드 날짜가 기준보다 이전이면 스킵
        if channel.collect_since and entry["upload_date"]:
            if entry["upload_date"] < channel.collect_since:
                logger.info(f"[채널체크] collect_since 필터 스킵: {video_id} (업로드={entry['upload_date'].date()}, 기준={channel.collect_since.date()})")
                continue
        elif channel.collect_since and not entry["upload_date"]:
            logger.info(f"[채널체크] upload_date 없음 — collect_since 필터 미적용: {video_id}")
        # 이미 완료된 요약이 있으면 스킵
        existing = await db.execute(
            sa_select(Summary).where(
                Summary.video_id == video_id,
                Summary.status == SummaryStatus.completed,
            )
        )
        if existing.scalar_one_or_none():
            continue

        # 진행 중인 요약도 스킵
        in_progress = await db.execute(
            sa_select(Summary).where(
                Summary.video_id == video_id,
                Summary.status.in_([SummaryStatus.pending, SummaryStatus.processing]),
            )
        )
        if in_progress.scalar_one_or_none():
            continue

        # Video 레코드가 없으면 메타데이터 수집 후 생성
        vid_row = await db.execute(
            sa_select(VideoModel).where(VideoModel.video_id == video_id)
        )
        video_row = vid_row.scalar_one_or_none()
        if not video_row:
            try:
                meta = fetch_metadata(video_id)
            except Exception as e:
                logger.warning(f"[채널체크] 메타데이터 수집 실패 ({video_id}): {e}")
                continue
            video_row = VideoModel(
                video_id=video_id,
                url=f"https://www.youtube.com/watch?v={video_id}",
                **meta,
            )
            db.add(video_row)
            await db.flush()

        # Summary 생성 → Celery 태스크 발행
        summary = Summary(video_id=video_id, status=SummaryStatus.pending)
        db.add(summary)
        await db.flush()
        await db.commit()

        countdown = new_count * 5
        summarize_video_task.apply_async((summary.id, video_id), countdown=countdown)
        new_count += 1
        logger.info(f"[채널체크] 신규 영상 요약 발행: {video_id} (시작 지연: {countdown}초)")

    # next_check_at 갱신
    channel.last_checked_at = now
    channel.next_check_at = now + timedelta(minutes=channel.check_interval_minutes)
    await db.commit()
    logger.info(f"[채널체크] 완료: {channel.name} — 신규 {new_count}개, 다음 체크: {channel.next_check_at}")
