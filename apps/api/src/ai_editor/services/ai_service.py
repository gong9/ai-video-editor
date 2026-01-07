"""AI service."""

import logging
from typing import Literal

from ai_editor.core.exceptions import NotFoundError, ProcessingError
from ai_editor.schemas import CutResponse, CutSegment
from ai_editor.services.transcribe_service import TranscribeService
from ai_editor.agents.editor_agent import EditorAgent

logger = logging.getLogger(__name__)


class AIService:
    """AI-powered video editing service."""

    def __init__(self) -> None:
        self.transcribe_service = TranscribeService()
        self.agent = EditorAgent()

    async def generate_cuts(
        self,
        video_id: str,
        target_duration: str,
        style: Literal["highlights", "summary", "compact"] = "highlights",
        instructions: str | None = None,
    ) -> CutResponse:
        """Generate AI-powered cut suggestions."""
        logger.info("=" * 60)
        logger.info("🚀 [AIService] 开始 AI 智能剪辑流程")
        logger.info(f"  🎬 Video ID: {video_id}")
        logger.info(f"  ⏱️  目标时长: {target_duration}")
        logger.info(f"  🎨 剪辑风格: {style}")
        if instructions:
            logger.info(f"  💡 用户指令: {instructions}")
        logger.info("=" * 60)

        # Get transcription
        logger.info("📋 [步骤 1/3] 获取视频转录...")
        transcript = await self.transcribe_service.get_transcription(video_id)
        if not transcript:
            logger.info("  ⚠️  未找到缓存，开始新转录...")
            # Try to transcribe first
            try:
                transcript = await self.transcribe_service.transcribe(video_id)
            except NotFoundError:
                logger.error(f"  ❌ 视频未找到: {video_id}")
                raise NotFoundError(f"Video not found: {video_id}")
        else:
            logger.info(f"  ✅ 使用缓存转录 (共 {len(transcript.segments)} 个片段)")

        # Parse target duration to seconds
        target_seconds = self._parse_duration(target_duration)
        logger.info(f"  📊 目标秒数: {target_seconds}s, 原始时长: {transcript.duration}s")

        # Call agent to generate cuts
        logger.info("🤖 [步骤 2/3] 调用 AI Agent 分析内容...")
        try:
            cuts = await self.agent.generate_cuts(
                transcript=transcript,
                target_seconds=target_seconds,
                style=style,
                instructions=instructions,
            )
        except Exception as e:
            logger.error(f"  ❌ AI 处理失败: {e}")
            raise ProcessingError(f"AI processing failed: {e}")

        # Calculate estimated duration
        logger.info("📐 [步骤 3/3] 计算最终结果...")
        estimated_seconds = sum(
            self._time_to_seconds(c.end) - self._time_to_seconds(c.start) for c in cuts
        )
        compression_ratio = estimated_seconds / transcript.duration if transcript.duration else 0

        logger.info("=" * 60)
        logger.info("✅ [AIService] AI 智能剪辑完成!")
        logger.info(f"  ✂️  生成片段数: {len(cuts)}")
        logger.info(f"  ⏱️  预估时长: {self._format_duration(estimated_seconds)}")
        logger.info(f"  📉 压缩比: {compression_ratio:.1%}")
        logger.info("=" * 60)

        return CutResponse(
            video_id=video_id,
            cuts=cuts,
            estimated_duration=self._format_duration(estimated_seconds),
            original_duration=self._format_duration(transcript.duration),
            compression_ratio=compression_ratio,
        )

    @staticmethod
    def _parse_duration(duration: str) -> int:
        """Parse duration string like '3min' to seconds."""
        duration = duration.lower().strip()
        if duration.endswith("min"):
            return int(duration[:-3]) * 60
        if duration.endswith("s"):
            return int(duration[:-1])
        if duration.endswith("h"):
            return int(duration[:-1]) * 3600
        # Try to parse as minutes
        try:
            return int(duration) * 60
        except ValueError:
            return 180  # Default 3 minutes

    @staticmethod
    def _time_to_seconds(time_str: str) -> float:
        """Convert HH:MM:SS to seconds."""
        parts = time_str.split(":")
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        if len(parts) == 2:
            return int(parts[0]) * 60 + int(parts[1])
        return float(parts[0])

    @staticmethod
    def _format_duration(seconds: float) -> str:
        """Format seconds to M:SS."""
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}:{secs:02d}"

