"""FFmpeg integration."""

import asyncio
import json
import logging
import shutil
from pathlib import Path
from typing import Any

from ai_editor.config import get_settings

logger = logging.getLogger(__name__)


def _get_ffmpeg_exe() -> str:
    """Get ffmpeg executable path, preferring system install, fallback to imageio-ffmpeg."""
    # Try system ffmpeg first
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    # Fallback to imageio-ffmpeg bundled binary
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def _get_ffprobe_exe() -> str:
    """Get ffprobe executable path."""
    # Try system ffprobe first
    system_ffprobe = shutil.which("ffprobe")
    if system_ffprobe:
        return system_ffprobe
    # imageio-ffmpeg doesn't include ffprobe, return None marker
    return ""


class FFmpegClient:
    """FFmpeg command wrapper."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.ffmpeg = _get_ffmpeg_exe()
        self.ffprobe = _get_ffprobe_exe()
        logger.info(f"Using ffmpeg: {self.ffmpeg}")
        logger.info(f"Using ffprobe: {self.ffprobe}")

    async def get_duration(self, video_path: str) -> float | None:
        """Get video duration in seconds."""
        info = await self.get_video_info(video_path)
        return info.get("duration")

    async def get_video_info(self, video_path: str) -> dict[str, Any]:
        """Get video metadata using ffprobe or ffmpeg fallback."""
        # Try ffprobe first if available
        if self.ffprobe:
            result = await self._get_video_info_ffprobe(video_path)
            if result:
                return result
        
        # Fallback to ffmpeg
        return await self._get_video_info_ffmpeg(video_path)

    async def _get_video_info_ffprobe(self, video_path: str) -> dict[str, Any]:
        """Get video metadata using ffprobe."""
        cmd = [
            self.ffprobe,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            video_path,
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                logger.error(f"ffprobe error: {stderr.decode()}")
                return {}

            data = json.loads(stdout.decode())
            format_info = data.get("format", {})
            streams = data.get("streams", [])

            # Find video stream
            video_stream = next((s for s in streams if s["codec_type"] == "video"), {})

            return {
                "duration": float(format_info.get("duration", 0)),
                "width": video_stream.get("width"),
                "height": video_stream.get("height"),
                "fps": self._parse_fps(video_stream.get("r_frame_rate", "0/1")),
            }
        except Exception as e:
            logger.error(f"ffprobe failed: {e}")
            return {}

    async def _get_video_info_ffmpeg(self, video_path: str) -> dict[str, Any]:
        """Get video metadata using ffmpeg (fallback when ffprobe unavailable)."""
        import re
        
        cmd = [
            self.ffmpeg,
            "-i", video_path,
            "-f", "null",
            "-"
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await process.communicate()
            
            output = stderr.decode()
            result: dict[str, Any] = {}
            
            # Parse duration: "Duration: 00:01:30.50"
            duration_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", output)
            if duration_match:
                hours, minutes, seconds = duration_match.groups()
                result["duration"] = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
            
            # Parse video stream resolution: "1920x1080" or "1920x1080 [SAR" etc.
            # Look for pattern like "1920x1080" where both numbers are reasonable (100-9999)
            resolution_match = re.search(r"(\d{3,4})x(\d{3,4})", output)
            if resolution_match:
                result["width"] = int(resolution_match.group(1))
                result["height"] = int(resolution_match.group(2))
            
            # Parse fps
            fps_match = re.search(r"(\d+(?:\.\d+)?)\s*fps", output)
            if fps_match:
                result["fps"] = float(fps_match.group(1))
            
            logger.info(f"Got video info via ffmpeg: {result}")
            return result
        except Exception as e:
            logger.error(f"Failed to get video info via ffmpeg: {e}")
            return {}

    async def cut_segment(
        self,
        input_path: str,
        output_path: str,
        start: str,
        end: str,
    ) -> None:
        """Cut a segment from video."""
        cmd = [
            self.ffmpeg,
            "-y",
            "-i", input_path,
            "-ss", start,
            "-to", end,
            "-c", "copy",
            output_path,
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()

        if process.returncode != 0:
            raise RuntimeError(f"FFmpeg cut failed: {stderr.decode()}")

        logger.info(f"Cut segment: {start} - {end} -> {output_path}")

    async def concat_segments(self, segment_paths: list[str], output_path: str) -> None:
        """Concatenate video segments."""
        if not segment_paths:
            raise ValueError("No segments to concatenate")

        if len(segment_paths) == 1:
            # Just copy single file
            Path(segment_paths[0]).rename(output_path)
            return

        # Create concat file with absolute paths
        concat_file = Path(output_path).with_suffix(".txt")
        # Use absolute paths to avoid path resolution issues
        abs_paths = [str(Path(p).resolve()) for p in segment_paths]
        concat_content = "\n".join(f"file '{p}'" for p in abs_paths)
        concat_file.write_text(concat_content)

        cmd = [
            self.ffmpeg,
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy",
            output_path,
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()

        # Cleanup
        concat_file.unlink()

        if process.returncode != 0:
            raise RuntimeError(f"FFmpeg concat failed: {stderr.decode()}")

        logger.info(f"Concatenated {len(segment_paths)} segments -> {output_path}")

    @staticmethod
    def _parse_fps(fps_str: str) -> float | None:
        """Parse FPS from ffprobe format (e.g., '30/1')."""
        try:
            if "/" in fps_str:
                num, den = fps_str.split("/")
                return float(num) / float(den) if float(den) != 0 else None
            return float(fps_str)
        except (ValueError, ZeroDivisionError):
            return None

