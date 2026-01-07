"""API dependencies."""

from typing import Annotated

from fastapi import Depends

from ai_editor.services.video_service import VideoService
from ai_editor.services.transcribe_service import TranscribeService
from ai_editor.services.ai_service import AIService
from ai_editor.services.export_service import ExportService


def get_video_service() -> VideoService:
    """Get video service instance."""
    return VideoService()


def get_transcribe_service() -> TranscribeService:
    """Get transcribe service instance."""
    return TranscribeService()


def get_ai_service() -> AIService:
    """Get AI service instance."""
    return AIService()


def get_export_service() -> ExportService:
    """Get export service instance."""
    return ExportService()


# Type aliases
VideoServiceDep = Annotated[VideoService, Depends(get_video_service)]
TranscribeServiceDep = Annotated[TranscribeService, Depends(get_transcribe_service)]
AIServiceDep = Annotated[AIService, Depends(get_ai_service)]
ExportServiceDep = Annotated[ExportService, Depends(get_export_service)]

