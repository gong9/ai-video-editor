"""Video service."""

import logging
from datetime import datetime
from pathlib import Path

from fastapi import UploadFile

from ai_editor.config import get_settings
from ai_editor.core.security import generate_id
from ai_editor.core.exceptions import ValidationError, NotFoundError
from ai_editor.schemas import VideoUploadResponse, VideoInfo
from ai_editor.integrations.ffmpeg import FFmpegClient

logger = logging.getLogger(__name__)


class VideoService:
    """Video management service."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.ffmpeg = FFmpegClient()

    async def upload(self, file: UploadFile) -> VideoUploadResponse:
        """Upload and process a video file."""
        if not file.filename:
            raise ValidationError("No filename provided")

        # Check file size
        content = await file.read()
        size = len(content)

        if size > self.settings.max_upload_size:
            raise ValidationError(
                f"File too large. Max size: {self.settings.max_upload_size // 1024 // 1024}MB"
            )

        # Generate video ID and save file
        video_id = generate_id("vid_")
        ext = Path(file.filename).suffix or ".mp4"
        filename = f"{video_id}{ext}"
        filepath = self.settings.upload_dir / filename

        filepath.write_bytes(content)
        logger.info(f"Saved video: {filepath}")

        # Get video duration
        duration = await self.ffmpeg.get_duration(str(filepath))

        return VideoUploadResponse(
            video_id=video_id,
            filename=file.filename,
            size=size,
            duration=duration,
        )

    async def get_info(self, video_id: str) -> VideoInfo | None:
        """Get video information."""
        filepath = self._find_video_file(video_id)
        if not filepath:
            return None

        info = await self.ffmpeg.get_video_info(str(filepath))
        stat = filepath.stat()

        return VideoInfo(
            video_id=video_id,
            filename=filepath.name,
            size=stat.st_size,
            duration=info.get("duration"),
            width=info.get("width"),
            height=info.get("height"),
            fps=info.get("fps"),
            created_at=datetime.fromtimestamp(stat.st_ctime).isoformat(),
        )

    def get_video_path(self, video_id: str) -> Path:
        """Get video file path."""
        filepath = self._find_video_file(video_id)
        if not filepath:
            raise NotFoundError(f"Video not found: {video_id}")
        return filepath

    def _find_video_file(self, video_id: str) -> Path | None:
        """Find video file by ID."""
        for ext in [".mp4", ".webm", ".mov", ".avi"]:
            filepath = self.settings.upload_dir / f"{video_id}{ext}"
            if filepath.exists():
                return filepath
        return None

    async def list_videos(self) -> list[VideoInfo]:
        """List all uploaded videos (fast, without ffmpeg probe)."""
        videos = []
        for ext in [".mp4", ".webm", ".mov", ".avi"]:
            for filepath in self.settings.upload_dir.glob(f"*{ext}"):
                video_id = filepath.stem
                if video_id.startswith("vid_"):
                    try:
                        stat = filepath.stat()
                        # Fast listing without ffmpeg probe
                        videos.append(VideoInfo(
                            video_id=video_id,
                            filename=filepath.name,
                            size=stat.st_size,
                            duration=None,  # Skip ffmpeg for speed
                            width=None,
                            height=None,
                            fps=None,
                            created_at=datetime.fromtimestamp(stat.st_ctime).isoformat(),
                        ))
                    except Exception as e:
                        logger.warning(f"Failed to get info for {video_id}: {e}")
        # Sort by created_at descending (newest first)
        videos.sort(key=lambda v: v.created_at, reverse=True)
        return videos

