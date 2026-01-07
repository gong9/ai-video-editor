"""Upload API endpoints."""

from fastapi import APIRouter, UploadFile, File, HTTPException

from ai_editor.api.deps import VideoServiceDep
from ai_editor.schemas import VideoUploadResponse, VideoInfo
from ai_editor.core.exceptions import ValidationError

router = APIRouter()


@router.get("/list")
async def list_videos(
    video_service: VideoServiceDep,
) -> list[VideoInfo]:
    """List all uploaded videos."""
    return await video_service.list_videos()


@router.post("", response_model=VideoUploadResponse)
async def upload_video(
    video_service: VideoServiceDep,
    file: UploadFile = File(...),
) -> VideoUploadResponse:
    """Upload a video file."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    if not file.content_type or not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="File must be a video")

    try:
        result = await video_service.upload(file)
        return result
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=e.message)


@router.get("/{video_id}", response_model=VideoInfo)
async def get_video_info(
    video_id: str,
    video_service: VideoServiceDep,
) -> VideoInfo:
    """Get video information."""
    result = await video_service.get_info(video_id)
    if not result:
        raise HTTPException(status_code=404, detail="Video not found")
    return result

