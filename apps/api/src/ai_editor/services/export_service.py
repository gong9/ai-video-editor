"""Export service."""

import logging
from typing import Literal

from ai_editor.config import get_settings
from ai_editor.core.security import generate_id
from ai_editor.core.exceptions import NotFoundError, ProcessingError
from ai_editor.schemas import CutSegment, ExportResponse, ExportStatus
from ai_editor.services.video_service import VideoService
from ai_editor.integrations.ffmpeg import FFmpegClient

logger = logging.getLogger(__name__)

# Simple in-memory job store (replace with Redis in production)
_jobs: dict[str, ExportStatus] = {}


class ExportService:
    """Video export service."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.video_service = VideoService()
        self.ffmpeg = FFmpegClient()
        self.output_dir = self.settings.upload_dir / "exports"
        self.output_dir.mkdir(exist_ok=True)

    async def create_export(
        self,
        video_id: str,
        cuts: list[CutSegment],
        format: Literal["mp4", "webm"] = "mp4",
        quality: Literal["low", "medium", "high"] = "medium",
    ) -> ExportResponse:
        """Create an export job."""
        # Verify video exists
        try:
            video_path = self.video_service.get_video_path(video_id)
        except NotFoundError:
            raise NotFoundError(f"Video not found: {video_id}")

        # Create job
        job_id = generate_id("job_")
        output_filename = f"{job_id}.{format}"
        output_path = self.output_dir / output_filename

        # Store job status
        _jobs[job_id] = ExportStatus(
            job_id=job_id,
            status="processing",
            progress=0,
        )

        # Process video (in production, this should be async/background)
        try:
            await self._process_export(
                job_id=job_id,
                video_path=video_path,
                output_path=output_path,
                cuts=cuts,
                quality=quality,
            )
        except Exception as e:
            logger.error(f"Export failed: {e}")
            _jobs[job_id] = ExportStatus(
                job_id=job_id,
                status="failed",
                error=str(e),
            )
            raise ProcessingError(f"Export failed: {e}")

        return ExportResponse(job_id=job_id)

    async def get_status(self, job_id: str) -> ExportStatus | None:
        """Get export job status."""
        return _jobs.get(job_id)

    async def _process_export(
        self,
        job_id: str,
        video_path: "Path",  # type: ignore
        output_path: "Path",  # type: ignore
        cuts: list[CutSegment],
        quality: str,
    ) -> None:
        """Process the export job.
        
        Args:
            job_id: Unique job identifier
            video_path: Source video path
            output_path: Output file path
            cuts: List of cut segments to export
            quality: Quality preset ("low", "medium", "high")
        """
        _jobs[job_id] = ExportStatus(job_id=job_id, status="processing", progress=10)
        logger.info(f"Starting export job {job_id} with quality={quality}, {len(cuts)} cuts")

        # Extract segments with re-encoding for precise cuts and quality control
        segment_paths = []
        for i, cut in enumerate(cuts):
            segment_path = self.output_dir / f"{job_id}_seg{i}.mp4"
            await self.ffmpeg.cut_segment(
                input_path=str(video_path),
                output_path=str(segment_path),
                start=cut.start,
                end=cut.end,
                quality=quality,      # Pass quality setting
                reencode=True,        # Enable re-encoding for better quality
            )
            segment_paths.append(str(segment_path))
            progress = 10 + int((i + 1) / len(cuts) * 70)
            _jobs[job_id] = ExportStatus(job_id=job_id, status="processing", progress=progress)

        # Concatenate segments (stream copy since segments are already re-encoded with same params)
        _jobs[job_id] = ExportStatus(job_id=job_id, status="processing", progress=85)
        await self.ffmpeg.concat_segments(
            segment_paths,
            str(output_path),
            quality=quality,
            reencode=False,  # Stream copy since segments already have consistent encoding
        )

        # Cleanup temp segments
        for seg_path in segment_paths:
            try:
                Path(seg_path).unlink()
            except Exception:
                pass

        # Update status with download API URL
        _jobs[job_id] = ExportStatus(
            job_id=job_id,
            status="completed",
            progress=100,
            url=f"/api/v1/export/download/{job_id}",
        )
        logger.info(f"Export completed: {output_path}")


from pathlib import Path  # noqa: E402

