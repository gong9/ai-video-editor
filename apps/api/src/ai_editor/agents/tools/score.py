"""Content scoring tool for video editing agent."""

import json
import logging
from typing import Any

from langchain.chat_models import init_chat_model
from langchain_core.tools import tool

from ai_editor.config import get_settings

logger = logging.getLogger(__name__)


@tool
def score_segments(
    segments: list[dict[str, Any]],
    criteria: str = "engagement",
) -> list[dict[str, Any]]:
    """为内容片段评分，确定保留优先级。

    Args:
        segments: 待评分的片段列表
        criteria: 评分标准 (engagement/information/narrative)

    Returns:
        评分后的片段列表，新增 score 和 reason 字段
    """
    if not segments:
        logger.info("  [score] 无片段需要评分")
        return []
    
    settings = get_settings()
    
    model = init_chat_model(
        "openai:gpt-4o-mini",
        api_key=settings.openai_api_key,
        base_url=settings.openai_api_base,
    )
    
    criteria_guide = {
        "engagement": "观众吸引力和娱乐性",
        "information": "信息密度和价值",
        "narrative": "叙事连贯性和逻辑",
    }
    
    segments_json = json.dumps(segments, ensure_ascii=False, indent=2)
    
    prompt = f"""为以下视频片段评分。

评分标准: {criteria} - {criteria_guide.get(criteria, criteria_guide["engagement"])}

片段列表:
{segments_json[:6000]}

请为每个片段添加:
- score: 0-1 的评分 (1 最高)
- reason: 评分理由 (简短)

返回完整的 JSON 数组，保留原有字段并添加 score 和 reason。只返回 JSON，不要其他内容。"""

    try:
        response = model.invoke(prompt)
        content = response.content
        
        start = content.find("[")
        end = content.rfind("]") + 1
        if start >= 0 and end > start:
            result = json.loads(content[start:end])
            logger.info(f"  [score] 评分完成: {len(result)} 个片段")
            return result
    except Exception as e:
        logger.warning(f"  [score] 评分失败: {e}")
    
    # 如果失败，返回原始片段加默认分数
    for seg in segments:
        seg["score"] = 0.5
        seg["reason"] = "默认评分"
    return segments
