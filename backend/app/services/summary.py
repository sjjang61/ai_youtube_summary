from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.video import Video
from app.models.summary import Summary, SummaryStatus


async def get_existing_completed_summary(db: AsyncSession, video_id: str) -> Summary | None:
    """완료된 요약이 이미 있으면 반환"""
    result = await db.execute(
        select(Summary)
        .where(Summary.video_id == video_id, Summary.status == SummaryStatus.completed)
        .order_by(Summary.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def get_or_create_video(db: AsyncSession, video_id: str, url: str, meta: dict) -> Video:
    """Video 레코드 조회 또는 생성"""
    result = await db.execute(select(Video).where(Video.video_id == video_id))
    video = result.scalar_one_or_none()
    if video:
        return video
    video = Video(
        video_id=video_id,
        url=url,
        title=meta.get("title"),
        channel=meta.get("channel"),
        duration=meta.get("duration"),
        thumbnail=meta.get("thumbnail"),
    )
    db.add(video)
    return video
