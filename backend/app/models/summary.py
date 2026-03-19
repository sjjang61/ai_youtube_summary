import enum
from datetime import datetime
from sqlalchemy import BigInteger, String, Text, DateTime, ForeignKey, Enum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class SummaryStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class Summary(Base):
    __tablename__ = "summaries"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    video_id: Mapped[str] = mapped_column(String(20), ForeignKey("videos.video_id"), nullable=False)
    status: Mapped[SummaryStatus] = mapped_column(
        Enum(SummaryStatus), default=SummaryStatus.pending, nullable=False
    )
    overall_summary: Mapped[str | None] = mapped_column(Text, comment="전체 요약")
    report_summary: Mapped[str | None] = mapped_column(Text, comment="보고서 형식 상세 요약")
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), server_default=func.now(), onupdate=func.now()
    )

    video: Mapped["Video"] = relationship("Video", back_populates="summaries")
    scenes: Mapped[list["Scene"]] = relationship("Scene", back_populates="summary_rel", order_by="Scene.scene_order")
