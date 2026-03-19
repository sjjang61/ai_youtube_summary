from datetime import datetime
from pydantic import BaseModel, field_validator


class ChannelCreateRequest(BaseModel):
    url: str
    check_interval_minutes: int  # 분 단위로 변환된 값
    start_at: datetime           # 첫 번째 체크 시각
    collect_since: datetime | None = None  # 이 시각 이후 업로드 영상만 수집 (None = 제한 없음)

    @field_validator("check_interval_minutes")
    @classmethod
    def validate_interval(cls, v: int) -> int:
        if v < 1:
            raise ValueError("check_interval_minutes는 1 이상이어야 합니다.")
        return v


class ChannelUpdateRequest(BaseModel):
    check_interval_minutes: int | None = None
    is_active: bool | None = None
    collect_since: datetime | None = None
    clear_collect_since: bool = False  # True 시 collect_since를 NULL로 초기화


class ChannelResponse(BaseModel):
    id: int
    channel_id: str
    url: str
    name: str | None
    thumbnail: str | None
    check_interval_minutes: int
    next_check_at: datetime | None
    last_checked_at: datetime | None
    collect_since: datetime | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
