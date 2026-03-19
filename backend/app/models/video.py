from datetime import datetime
from sqlalchemy import BigInteger, String, Integer, Text, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Video(Base):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    video_id: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, comment="YouTube video_id")
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    title: Mapped[str | None] = mapped_column(String(512))
    channel: Mapped[str | None] = mapped_column(String(256))
    channel_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True, comment="YouTube channel_id")
    storyboard_json: Mapped[str | None] = mapped_column(Text, nullable=True, comment="스토리보드 스프라이트 메타데이터 (JSON)")
    duration: Mapped[int | None] = mapped_column(Integer, comment="영상 길이(초)")
    thumbnail: Mapped[str | None] = mapped_column(String(512))
    language: Mapped[str | None] = mapped_column(String(10), comment="자막 언어")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), server_default=func.now(), onupdate=func.now()
    )

    summaries: Mapped[list["Summary"]] = relationship("Summary", back_populates="video")
