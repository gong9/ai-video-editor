"""API v1 router aggregation."""

from fastapi import APIRouter

from ai_editor.api.v1 import upload, transcribe, ai, export, video

api_router = APIRouter()

api_router.include_router(upload.router, prefix="/upload", tags=["upload"])
api_router.include_router(transcribe.router, prefix="/transcribe", tags=["transcribe"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(export.router, prefix="/export", tags=["export"])
api_router.include_router(video.router, prefix="/video", tags=["video"])

