from fastapi import APIRouter
from app.api.v1.summaries import router as summaries_router
from app.api.v1.channels import router as channels_router

router = APIRouter()
router.include_router(summaries_router)
router.include_router(channels_router)
