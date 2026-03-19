import json
from datetime import datetime
from pydantic import BaseModel, model_validator


class StoryboardSchema(BaseModel):
    sprites: list[str]
    rows: int
    cols: int
    width: int
    height: int
    interval: float


class VideoSchema(BaseModel):
    video_id: str
    title: str | None
    channel: str | None
    thumbnail: str | None
    duration: int | None
    created_at: datetime
    storyboard: StoryboardSchema | None = None

    model_config = {"from_attributes": True}

    @model_validator(mode="before")
    @classmethod
    def parse_storyboard(cls, data):
        if hasattr(data, "__dict__"):
            raw = getattr(data, "storyboard_json", None)
            obj = data.__dict__.copy()
            obj["storyboard"] = json.loads(raw) if raw else None
            return obj
        if isinstance(data, dict) and "storyboard_json" in data:
            raw = data.get("storyboard_json")
            data = dict(data)
            data["storyboard"] = json.loads(raw) if raw else None
        return data
