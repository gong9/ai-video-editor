"""Content analysis tool for video editing agent."""

import json
import logging
from typing import Any

from langchain.chat_models import init_chat_model
from langchain_core.tools import tool

from ai_editor.config import get_settings

logger = logging.getLogger(__name__)


@tool
def analyze_transcript(
    transcript: str,
    style: str = "highlights",
    target_duration: int = 180,
) -> list[dict[str, Any]]:
    """分析视频转录文本，识别有价值的内容片段。

    根据剪辑风格分析转录文本，找出重要的时间段和内容。

    Args:
        transcript: 带时间戳的转录文本，格式为 "[HH:MM:SS - HH:MM:SS] 文本内容"
        style: 剪辑风格 (highlights/summary/compact)
        target_duration: 目标总时长（秒），需要识别足够的片段来满足此时长

    Returns:
        分析结果列表，每项包含 start, end, content, type, importance
    """
    settings = get_settings()
    
    model = init_chat_model(
        "openai:gpt-4o-mini",
        api_key=settings.openai_api_key,
        base_url=settings.openai_api_base,
    )
    
    style_guide = {
        "highlights": "找出最精彩、最有吸引力的高潮片段",
        "summary": "找出核心观点和总结性内容",
        "compact": "识别冗余内容（口头禅、停顿、重复）以便去除",
    }
    
    target_min = target_duration // 60
    target_sec = target_duration % 60
    
    prompt = f"""分析以下转录文本，识别有价值的内容片段。

剪辑风格: {style} - {style_guide.get(style, style_guide["highlights"])}
目标时长: {target_min}分{target_sec}秒 (约{target_duration}秒)

转录文本:
{transcript[:8000]}

请返回 JSON 数组，每个片段包含:
- start: 开始时间 (HH:MM:SS)
- end: 结束时间 (HH:MM:SS)  
- content: 内容摘要 (简短描述)
- type: 类型 (intro/key_point/example/climax/conclusion/filler)
- importance: 重要性 (high/medium/low)

重要要求：
1. 识别足够多的片段，总时长至少达到 {target_duration} 秒
2. 剪辑点必须选在句子结束处或说话停顿处，不要在句子中间打断
3. 每个片段应该是一个完整的语义单元（一段完整的话、一个完整的观点）
4. start 时间应该是一句话的开头，end 时间应该是一句话的结尾

只返回 JSON 数组，不要其他内容。"""

    try:
        response = model.invoke(prompt)
        content = response.content
        
        # 解析 JSON
        start = content.find("[")
        end = content.rfind("]") + 1
        if start >= 0 and end > start:
            result = json.loads(content[start:end])
            logger.info(f"  [analyze] 识别到 {len(result)} 个片段")
            return result
    except Exception as e:
        logger.warning(f"  [analyze] 解析失败: {e}")
    
    return []
