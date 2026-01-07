"""Video editor agent using DeepAgents framework."""

import logging
import uuid
from typing import Literal

from deepagents import create_deep_agent
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import MemorySaver
from langgraph.store.memory import InMemoryStore

from ai_editor.config import get_settings
from ai_editor.schemas import TranscribeResponse, CutSegment
from ai_editor.agents.prompts import EDITOR_SYSTEM_PROMPT
from ai_editor.agents.tools import analyze_transcript, score_segments, select_cuts

logger = logging.getLogger(__name__)


class EditorAgent:
    """AI-powered video editor agent using DeepAgents."""

    _checkpointer = None
    _store = None

    def __init__(self) -> None:
        self.settings = get_settings()

        if EditorAgent._checkpointer is None:
            EditorAgent._checkpointer = MemorySaver()
            logger.info("  [init] MemorySaver initialized")

        if EditorAgent._store is None:
            EditorAgent._store = InMemoryStore()
            logger.info("  [init] InMemoryStore initialized")

        self.model = init_chat_model(
            "openai:gpt-4o",
            api_key=self.settings.openai_api_key,
            base_url=self.settings.openai_api_base,
        )

        self.agent = create_deep_agent(
            model=self.model,
            tools=[analyze_transcript, score_segments, select_cuts],
            system_prompt=EDITOR_SYSTEM_PROMPT,
            checkpointer=EditorAgent._checkpointer,
            store=EditorAgent._store,
            debug=self.settings.debug,
            name="video_editor_agent",
        )

    async def generate_cuts(
        self,
        transcript: TranscribeResponse,
        target_seconds: int,
        style: Literal["highlights", "summary", "compact"] = "highlights",
        instructions: str | None = None,
        thread_id: str | None = None,
    ) -> list[CutSegment]:
        """使用 DeepAgent 生成剪辑方案。"""
        if thread_id is None:
            thread_id = str(uuid.uuid4())

        logger.info("=" * 60)
        logger.info("[EditorAgent] 开始生成剪辑片段")
        logger.info(
            f"  target={target_seconds}s, style={style}, segments={len(transcript.segments)}"
        )
        logger.info(f"  duration={transcript.duration:.1f}s, thread={thread_id[:8]}")

        transcript_text = self._format_transcript(transcript)

        user_message = f"""请分析以下视频转录，生成剪辑方案。

## 转录文本
{transcript_text}

## 要求
- 目标时长: {target_seconds} 秒
- 剪辑风格: {style}
- 原视频时长: {transcript.duration} 秒

请按顺序调用工具：
1. analyze_transcript(transcript=转录文本, style="{style}", target_duration={target_seconds}) - 分析内容，识别足够多的片段
2. score_segments(segments=分析结果) - 评分
3. select_cuts(scored_segments=评分结果, target_duration={target_seconds}, total_duration={transcript.duration}) - 选择片段

重要：分析时要识别足够多的片段，使总时长能够达到 {target_seconds} 秒。
"""
        if instructions:
            user_message += f"\n## 额外指令\n{instructions}\n"

        logger.info("[EditorAgent] 调用 DeepAgent...")

        config = {"configurable": {"thread_id": thread_id}}
        step = 0
        select_cuts_result = None
        thinking_buffer = []  # 收集 LLM 输出

        async for event in self.agent.astream_events(
            {"messages": [{"role": "user", "content": user_message}]},
            config=config,
            version="v2",
        ):
            event_type = event.get("event", "")

            if event_type == "on_chat_model_start":
                step += 1
                thinking_buffer = []
                logger.info(f"  [{step}] thinking...")

            elif event_type == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk", {})
                if hasattr(chunk, "content") and chunk.content:
                    thinking_buffer.append(chunk.content)

            elif event_type == "on_chat_model_end":
                # 显示思考摘要（第一行非空内容，最多 80 字符）
                text = "".join(thinking_buffer).strip()
                if text:
                    first_line = text.split("\n")[0][:80]
                    if first_line:
                        logger.info(f"       => {first_line}")

            elif event_type == "on_tool_start":
                step += 1
                tool_name = event.get("name", "")
                logger.info(f"  [{step}] {tool_name}")

            elif event_type == "on_tool_end":
                tool_name = event.get("name", "")
                output = event.get("data", {}).get("output", None)
                if tool_name == "select_cuts" and output:
                    if hasattr(output, "content"):
                        select_cuts_result = output.content
                    else:
                        select_cuts_result = output

        cuts = self._extract_from_tool_result(select_cuts_result)

        logger.info(f"[EditorAgent] 完成: {len(cuts)} 个片段")
        for i, cut in enumerate(cuts):
            logger.info(f"  [{i+1}] {cut.start} - {cut.end} ({cut.score:.2f})")
        logger.info("=" * 60)

        return cuts

    def _format_transcript(self, transcript: TranscribeResponse) -> str:
        lines = []
        for seg in transcript.segments:
            lines.append(f"[{seg.start} - {seg.end}] {seg.text}")
        return "\n".join(lines)

    def _extract_from_tool_result(self, tool_result) -> list[CutSegment]:
        """从 select_cuts 工具结果中提取片段。"""
        import json

        if tool_result is None:
            logger.warning("select_cuts 未返回结果")
            return []

        # 如果是列表，直接用
        if isinstance(tool_result, list):
            try:
                return [CutSegment(**item) for item in tool_result]
            except Exception as e:
                logger.warning(f"解析列表失败: {e}")

        # 如果是字符串，解析 JSON
        if isinstance(tool_result, str):
            try:
                start = tool_result.find("[")
                end = tool_result.rfind("]") + 1
                if start >= 0 and end > start:
                    data = json.loads(tool_result[start:end])
                    return [CutSegment(**item) for item in data]
            except (json.JSONDecodeError, ValueError) as e:
                logger.warning(f"解析 JSON 失败: {e}")

        logger.warning(f"未知结果类型: {type(tool_result)}")
        return []
