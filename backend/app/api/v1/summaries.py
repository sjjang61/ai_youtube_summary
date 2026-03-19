from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.schemas.summary import (
    SummaryCreateRequest,
    SummaryCreateResponse,
    SummaryDetailResponse,
    SummaryListResponse,
    SummaryListItem,
)
from app.services.youtube import extract_video_id, fetch_metadata
from app.services.summary import get_existing_completed_summary, get_or_create_video
from app.models.video import Video
from app.models.summary import Summary, SummaryStatus
from app.worker.tasks import summarize_video_task

router = APIRouter(prefix="/summaries", tags=["summaries"])


@router.post("", response_model=SummaryCreateResponse)
async def create_summary(req: SummaryCreateRequest, db: AsyncSession = Depends(get_db)):
    """영상 요약 요청"""
    try:
        video_id = extract_video_id(req.url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 완료된 요약이 있으면 바로 반환
    existing = await get_existing_completed_summary(db, video_id)
    if existing:
        return SummaryCreateResponse(
            summary_id=existing.id,
            video_id=video_id,
            status=existing.status,
            message="기존 요약 결과를 반환합니다.",
        )

    # 영상 메타데이터 수집
    try:
        meta = fetch_metadata(video_id)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"영상 메타데이터 수집 실패: {str(e)}")

    video = await get_or_create_video(db, video_id, req.url, meta)
    summary = Summary(video_id=video_id, status=SummaryStatus.pending)
    db.add(summary)
    await db.flush()  # summary.id 확보
    await db.commit()
    await db.refresh(summary)

    summarize_video_task.delay(summary.id, video_id)

    return SummaryCreateResponse(
        summary_id=summary.id,
        video_id=video_id,
        status=summary.status,
        message="요약 분석이 시작되었습니다.",
    )


@router.get("/{summary_id}", response_model=SummaryDetailResponse)
async def get_summary(summary_id: int, db: AsyncSession = Depends(get_db)):
    """요약 상세 조회 (폴링용)"""
    result = await db.execute(
        select(Summary)
        .where(Summary.id == summary_id)
        .options(selectinload(Summary.video), selectinload(Summary.scenes))
    )
    summary = result.scalar_one_or_none()
    if not summary:
        raise HTTPException(status_code=404, detail="요약 정보를 찾을 수 없습니다.")
    return SummaryDetailResponse.from_orm_summary(summary)


@router.get("", response_model=SummaryListResponse)
async def list_summaries(
    page: int = 1,
    size: int = 20,
    q: str = "",
    db: AsyncSession = Depends(get_db),
):
    """요약 이력 목록 조회"""
    offset = (page - 1) * size

    base_query = (
        select(Summary)
        .join(Video, Summary.video_id == Video.video_id)
        .where(Summary.status == SummaryStatus.completed)
    )

    if q:
        base_query = base_query.where(
            Video.title.ilike(f"%{q}%") | Video.channel.ilike(f"%{q}%")
        )

    # 전체 카운트
    count_result = await db.execute(select(func.count()).select_from(base_query.subquery()))
    total = count_result.scalar_one()

    # 페이지 데이터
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
