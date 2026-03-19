from datetime import datetime
from pydantic import BaseModel
from app.models.summary import SummaryStatus
from app.schemas.video import VideoSchema


class SceneSchema(BaseModel):
    id: int
    start_seconds: int
    timestamp_label: str | None
    title: str | None
    summary: str | None
    key_quote: str | None = None

    model_config = {"from_attributes": True}


class SummaryCreateRequest(BaseModel):
    url: str


class SummaryCreateResponse(BaseModel):
    summary_id: int
    video_id: str
    status: SummaryStatus
    message: str


class SummaryDetailResponse(BaseModel):
    summary_id: int
    status: SummaryStatus
    video: VideoSchema | None
    overall_summary: str | None
    report_summary: str | None = None
    scenes: list[SceneSchema]
    error_message: str | None = None

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_summary(cls, summary) -> "SummaryDetailResponse":
        return cls(
            summary_id=summary.id,
            status=summary.status,
            video=VideoSchema.model_validate(summary.video) if summary.video else None,
            overall_summary=summary.overall_summary,
            report_summary=summary.report_summary,
            scenes=[SceneSchema.model_validate(s) for s in (summary.scenes or [])],
            error_message=summary.error_message,
        )


class SummaryListItem(BaseModel):
    summary_id: int
    video_id: str
    title: str | None
    channel: str | None
    thumbnail: str | None
    overall_summary: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class SummaryListResponse(BaseModel):
    total: int
    page: int
    size: int
    items: list[SummaryListItem]
