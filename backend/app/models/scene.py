from sqlalchemy import BigInteger, Integer, String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Scene(Base):
    __tablename__ = "scenes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    summary_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("summaries.id"), nullable=False)
    start_seconds: Mapped[int] = mapped_column(Integer, nullable=False, comment="구간 시작 시간(초)")
    timestamp_label: Mapped[str | None] = mapped_column(String(20), comment="표시용 타임스탬프 (예: 1:23)")
    title: Mapped[str | None] = mapped_column(String(512))
    summary: Mapped[str | None] = mapped_column(Text)
    key_quote: Mapped[str | None] = mapped_column(Text, comment="해당 구간 핵심 문장/인용")
    scene_order: Mapped[int | None] = mapped_column(Integer, comment="순서")

    summary_rel: Mapped["Summary"] = relationship("Summary", back_populates="scenes")
