from datetime import datetime
from sqlalchemy import BigInteger, String, Integer, Boolean, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Channel(Base):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    channel_id: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, comment="YouTube channel ID"
    )
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    name: Mapped[str | None] = mapped_column(String(256))
    thumbnail: Mapped[str | None] = mapped_column(String(512))
    check_interval_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=60, comment="체크 주기 (분)"
    )
    next_check_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, comment="다음 체크 예정 시각"
    )
    last_checked_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, comment="마지막 체크 시각"
    )
    collect_since: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, comment="이 시각 이후 업로드된 영상만 수집"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), server_default=func.now(), onupdate=func.now()
    )
