"""Export schemas."""

from typing import Literal

from pydantic import BaseModel

from ai_editor.schemas.ai import CutSegment


class ExportRequest(BaseModel):
    """Export request."""

    video_id: str
    cuts: list[CutSegment]
    format: Literal["mp4", "webm"] = "mp4"
    quality: Literal["low", "medium", "high"] = "medium"


class ExportStatus(BaseModel):
    """Export job status."""

    job_id: str
    status: Literal["pending", "processing", "completed", "failed"]
    progress: int = 0  # 0-100
    url: str | None = None
    error: str | None = None


class ExportResponse(BaseModel):
    """Export response."""

    job_id: str
    message: str = "Export job created"

