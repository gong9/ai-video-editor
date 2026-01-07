"""Transcribe service."""

import json
import logging
from pathlib import Path

from ai_editor.config import get_settings
from ai_editor.core.exceptions import NotFoundError, ProcessingError
from ai_editor.schemas import TranscribeResponse, TranscriptSegment
from ai_editor.integrations.whisper import WhisperClient
from ai_editor.services.video_service import VideoService

logger = logging.getLogger(__name__)


class TranscribeService:
    """Audio transcription service."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.whisper = WhisperClient()
        self.video_service = VideoService()
        self.cache_dir = self.settings.upload_dir / "transcripts"
        self.cache_dir.mkdir(exist_ok=True)

    async def transcribe(self, video_id: str) -> TranscribeResponse:
        """Transcribe video audio."""
        logger.info("=" * 50)
        logger.info("🎤 [TranscribeService] 开始转录视频")
        logger.info(f"  🎬 Video ID: {video_id}")

        # Check cache first
        cached = await self.get_transcription(video_id)
        if cached:
            logger.info(f"  💾 使用缓存的转录结果 (共 {len(cached.segments)} 个片段)")
            return cached

        # Get video file
        try:
            video_path = self.video_service.get_video_path(video_id)
            logger.info(f"  📁 视频路径: {video_path}")
        except NotFoundError:
            logger.error(f"  ❌ 视频未找到: {video_id}")
            raise NotFoundError(f"Video not found: {video_id}")

        # Transcribe
        logger.info("  🎙️  调用 Whisper API 进行语音识别...")
        logger.info(f"  🔗 API Base: {self.whisper.base_url}")
        try:
            result = await self.whisper.transcribe(str(video_path))
            logger.info(f"  ✅ 转录成功: {len(result.get('segments', []))} 个片段")
        except Exception as e:
            logger.error(f"  ❌ 转录失败: {e}")
            raise ProcessingError(f"Transcription failed: {e}")

        # Build response
        segments = [
            TranscriptSegment(
                start=self._format_time(seg["start"]),
                end=self._format_time(seg["end"]),
                text=seg["text"],
            )
            for seg in result["segments"]
        ]

        response = TranscribeResponse(
            video_id=video_id,
            segments=segments,
            full_text=result["text"],
            language=result.get("language", "zh"),
            duration=result.get("duration", 0),
        )

        # Cache result
        self._save_cache(video_id, response)

        return response

    async def get_transcription(self, video_id: str) -> TranscribeResponse | None:
        """Get cached transcription."""
        cache_file = self.cache_dir / f"{video_id}.json"
        if not cache_file.exists():
            return None

        try:
            data = json.loads(cache_file.read_text())
            return TranscribeResponse(**data)
        except Exception as e:
            logger.warning(f"Failed to load cache: {e}")
            return None

    def _save_cache(self, video_id: str, response: TranscribeResponse) -> None:
        """Save transcription to cache."""
        cache_file = self.cache_dir / f"{video_id}.json"
        cache_file.write_text(response.model_dump_json(indent=2))

    @staticmethod
    def _format_time(seconds: float) -> str:
        """Format seconds to HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

