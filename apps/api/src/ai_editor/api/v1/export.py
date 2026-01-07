"""Export API endpoints."""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ai_editor.api.deps import ExportServiceDep
from ai_editor.schemas import ExportRequest, ExportResponse, ExportStatus
from ai_editor.core.exceptions import NotFoundError, ProcessingError
from ai_editor.config import get_settings

router = APIRouter()


@router.get("/download/{job_id}")
async def download_export(job_id: str) -> FileResponse:
    """Download exported video file."""
    settings = get_settings()
    # Try common extensions
    for ext in [".mp4", ".webm"]:
        file_path = settings.upload_dir / "exports" / f"{job_id}{ext}"
        if file_path.exists():
            return FileResponse(
                path=str(file_path),
                media_type="video/mp4",
                filename=f"export_{job_id}{ext}",
            )
    raise HTTPException(status_code=404, detail="Export file not found")


@router.post("", response_model=ExportResponse)
async def create_export(
    request: ExportRequest,
    export_service: ExportServiceDep,
) -> ExportResponse:
    """Create an export job."""
    try:
        result = await export_service.create_export(
            video_id=request.video_id,
            cuts=request.cuts,
            format=request.format,
            quality=request.quality,
        )
        return result
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except ProcessingError as e:
        raise HTTPException(status_code=500, detail=e.message)


@router.get("/{job_id}", response_model=ExportStatus)
async def get_export_status(
    job_id: str,
    export_service: ExportServiceDep,
) -> ExportStatus:
    """Get export job status."""
    result = await export_service.get_status(job_id)
    if not result:
        raise HTTPException(status_code=404, detail="Export job not found")
    return result

