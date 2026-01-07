"""Editor agent using Deep Agents."""

import json
import logging
from typing import Literal

from langchain_openai import ChatOpenAI

from ai_editor.config import get_settings
from ai_editor.schemas import TranscribeResponse, CutSegment
from ai_editor.agents.prompts import EDITOR_SYSTEM_PROMPT, ANALYZER_PROMPT

logger = logging.getLogger(__name__)


class EditorAgent:
    """AI-powered video editor agent."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.model = ChatOpenAI(
            model="gpt-4o",
            api_key=self.settings.openai_api_key,
            base_url=self.settings.openai_api_base,
        )

    async def generate_cuts(
        self,
        transcript: TranscribeResponse,
        target_seconds: int,
        style: Literal["highlights", "summary", "compact"] = "highlights",
        instructions: str | None = None,
    ) -> list[CutSegment]:
        """Generate cut suggestions based on transcript."""
        logger.info("=" * 50)
        logger.info("🎬 [EditorAgent] 开始生成剪辑片段")
        logger.info(f"  📊 参数: target_seconds={target_seconds}, style={style}")
        logger.info(f"  📝 转录片段数: {len(transcript.segments)}")
        logger.info(f"  ⏱️  视频总时长: {transcript.duration}秒")
        if instructions:
            logger.info(f"  💡 用户指令: {instructions}")

        # Format transcript for the prompt
        transcript_text = self._format_transcript(transcript)
        logger.info(f"  📄 格式化转录文本: {len(transcript_text)} 字符")

        # Build prompt
        user_prompt = ANALYZER_PROMPT.format(
            transcript=transcript_text,
            target_seconds=target_seconds,
            style=style,
            instructions=f"额外要求：{instructions}" if instructions else "",
        )

        # Call LLM
        messages = [
            {"role": "system", "content": EDITOR_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]

        logger.info("🤖 [EditorAgent] 调用 LLM 分析视频内容...")
        logger.info(f"  🔗 API Base: {self.settings.openai_api_base}")
        logger.info(f"  🧠 Model: gpt-4o")

        try:
            response = await self.model.ainvoke(messages)
            content = response.content
            logger.info("✅ [EditorAgent] LLM 响应成功")
            logger.info(f"  📏 响应长度: {len(content)} 字符")
            logger.debug(f"  📋 响应内容: {content[:500]}...")
        except Exception as e:
            logger.error(f"❌ [EditorAgent] LLM 调用失败: {e}")
            raise

        # Parse response
        logger.info("🔍 [EditorAgent] 解析 LLM 响应...")
        cuts = self._parse_cuts(content)
        logger.info(f"  ✂️  解析出 {len(cuts)} 个剪辑片段")

        # Validate and adjust cuts
        logger.info("🔧 [EditorAgent] 验证和调整剪辑片段...")
        cuts = self._validate_cuts(cuts, transcript.duration, target_seconds)
        logger.info(f"  ✅ 最终有效片段: {len(cuts)} 个")
        for i, cut in enumerate(cuts):
            logger.info(f"    [{i+1}] {cut.start} - {cut.end}: {cut.reason[:30]}...")

        logger.info("🎬 [EditorAgent] 剪辑片段生成完成")
        logger.info("=" * 50)

        return cuts

    def _format_transcript(self, transcript: TranscribeResponse) -> str:
        """Format transcript for the prompt."""
        lines = []
        for seg in transcript.segments:
            lines.append(f"[{seg.start} - {seg.end}] {seg.text}")
        return "\n".join(lines)

    def _parse_cuts(self, content: str) -> list[CutSegment]:
        """Parse LLM response to CutSegment list."""
        # Try to extract JSON from response
        try:
            # Find JSON array in response
            start = content.find("[")
            end = content.rfind("]") + 1
            if start >= 0 and end > start:
                json_str = content[start:end]
                data = json.loads(json_str)
                return [CutSegment(**item) for item in data]
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Failed to parse cuts: {e}")

        # Return empty list if parsing fails
        return []

    def _validate_cuts(
        self, cuts: list[CutSegment], total_duration: float, target_seconds: int
    ) -> list[CutSegment]:
        """Validate and adjust cuts."""
        if not cuts:
            # If no cuts, return the first portion of the video
            return [
                CutSegment(
                    start="00:00:00",
                    end=self._seconds_to_time(min(target_seconds, total_duration)),
                    reason="默认片段",
                    score=1.0,
                )
            ]

        # Sort by start time
        cuts.sort(key=lambda c: self._time_to_seconds(c.start))

        # Remove overlaps
        valid_cuts = []
        for cut in cuts:
            if not valid_cuts:
                valid_cuts.append(cut)
            else:
                last_end = self._time_to_seconds(valid_cuts[-1].end)
                curr_start = self._time_to_seconds(cut.start)
                if curr_start >= last_end:
                    valid_cuts.append(cut)

        return valid_cuts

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
    def _seconds_to_time(seconds: float) -> str:
        """Convert seconds to HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
