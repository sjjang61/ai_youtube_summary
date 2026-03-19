from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.channel import Channel
from app.models.video import Video
from app.models.summary import Summary, SummaryStatus
from app.schemas.channel import ChannelCreateRequest, ChannelResponse, ChannelUpdateRequest
from app.schemas.summary import SummaryListItem, SummaryListResponse
from app.services.channel import fetch_channel_info

router = APIRouter(prefix="/channels", tags=["channels"])


@router.get("", response_model=list[ChannelResponse])
async def list_channels(db: AsyncSession = Depends(get_db)):
    """등록된 관심 채널 목록 조회"""
    result = await db.execute(select(Channel).order_by(Channel.created_at.desc()))
    return result.scalars().all()


@router.post("", response_model=ChannelResponse)
async def create_channel(req: ChannelCreateRequest, db: AsyncSession = Depends(get_db)):
    """관심 채널 등록"""
    try:
        info = fetch_channel_info(req.url)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"채널 정보 수집 실패: {str(e)}")

    existing = await db.execute(
        select(Channel).where(Channel.channel_id == info["channel_id"])
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="이미 등록된 채널입니다.")

    channel = Channel(
        channel_id=info["channel_id"],
        url=req.url,
        name=info["name"],
        thumbnail=info["thumbnail"],
        check_interval_minutes=req.check_interval_minutes,
        next_check_at=req.start_at,
        collect_since=req.collect_since,
        is_active=True,
    )
    db.add(channel)
    await db.commit()
    await db.refresh(channel)
    return channel


@router.patch("/{channel_id}", response_model=ChannelResponse)
async def update_channel(
    channel_id: int,
    req: ChannelUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """체크 주기 / 활성 상태 변경"""
    channel = await db.get(Channel, channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="채널을 찾을 수 없습니다.")

    if req.check_interval_minutes is not None:
        channel.check_interval_minutes = req.check_interval_minutes
    if req.is_active is not None:
        channel.is_active = req.is_active
    if req.clear_collect_since:
        channel.collect_since = None
    elif req.collect_since is not None:
        channel.collect_since = req.collect_since

    await db.commit()
    await db.refresh(channel)
    return channel


@router.delete("/{channel_id}", status_code=204)
async def delete_channel(channel_id: int, db: AsyncSession = Depends(get_db)):
    """관심 채널 삭제"""
    channel = await db.get(Channel, channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="채널을 찾을 수 없습니다.")
    await db.delete(channel)
    await db.commit()


@router.get("/{channel_id}/summaries", response_model=SummaryListResponse)
async def list_channel_summaries(
    channel_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """채널에 속한 완료된 요약 목록 조회 (최신순)"""
    channel = await db.get(Channel, channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="채널을 찾을 수 없습니다.")

    offset = (page - 1) * size
    base_query = (
        select(Summary)
        .join(Video, Summary.video_id == Video.video_id)
        .where(
            Summary.status == SummaryStatus.completed,
            Video.channel_id == channel.channel_id,
        )
    )

    count_result = await db.execute(select(func.count()).select_from(base_query.subquery()))
    total = count_result.scalar_one()

    items_result = await db.execute(
        base_query.options(selectinload(Summary.video))
        .order_by(Summary.created_at.desc())
        .offset(offset)
        .limit(size)
    )
    summaries = items_result.scalars().all()

    items = [
        SummaryListItem(
            summary_id=s.id,
            video_id=s.video_id,
            title=s.video.title if s.video else None,
            channel=s.video.channel if s.video else None,
            thumbnail=s.video.thumbnail if s.video else None,
            overall_summary=s.overall_summary,
            created_at=s.created_at,
        )
        for s in summaries
    ]
    return SummaryListResponse(total=total, page=page, size=size, items=items)


@router.post("/{channel_id}/run", status_code=202)
async def run_channel_now(channel_id: int, db: AsyncSession = Depends(get_db)):
    """채널 신규 영상 분석을 즉시 강제 실행"""
    from app.worker.tasks import process_channel_task

    channel = await db.get(Channel, channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="채널을 찾을 수 없습니다.")
    if not channel.is_active:
        raise HTTPException(status_code=400, detail="비활성 채널은 강제 실행할 수 없습니다.")

    process_channel_task.delay(channel_id)
    return {"message": f"채널 '{channel.name}' 분석을 시작했습니다."}
