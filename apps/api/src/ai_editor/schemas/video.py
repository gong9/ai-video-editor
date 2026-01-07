"""Video schemas."""

from pydantic import BaseModel


class VideoUploadResponse(BaseModel):
    """Video upload response."""

    video_id: str
    filename: str
    size: int
    duration: float | None = None
    message: str = "Upload successful"


class VideoInfo(BaseModel):
    """Video information."""

    video_id: str
    filename: str
    size: int
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    created_at: str

