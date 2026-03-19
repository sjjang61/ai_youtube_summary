from celery import Celery
from app.config import settings

celery_app = Celery(
    "youtube_summary",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.worker.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Seoul",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    # 관심 채널 신규 영상 감지: 60초마다 실행
    beat_schedule={
        "check-channels-every-minute": {
            "task": "app.worker.tasks.check_channels_task",
            "schedule": 60.0,
        },
    },
)
