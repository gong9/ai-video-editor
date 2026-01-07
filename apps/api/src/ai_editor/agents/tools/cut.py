"""Video cutting tool for video editing agent."""

import logging
from typing import Any

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def select_cuts(
    scored_segments: list[dict[str, Any]],
    target_duration: int,
    total_duration: float,
) -> list[dict[str, str]]:
    """根据目标时长选择最终保留的片段。

    Args:
        scored_segments: 已评分的片段列表
        target_duration: 目标总时长（秒）
        total_duration: 原视频总时长（秒）

    Returns:
        最终选择的片段列表
    """
    if not scored_segments:
        logger.info("  [select] 无片段可选")
        return []

    # 按分数排序
    sorted_segments = sorted(
        scored_segments,
        key=lambda x: float(x.get("score", 0)),
        reverse=True,
    )

    selected = []
    current_duration = 0

    # 片段余量（秒）：开始提前、结束延后，避免讲话被突然打断
    margin = 0.5
    
    for seg in sorted_segments:
        start_sec = _time_to_seconds(seg.get("start", "0:0:0"))
        end_sec = _time_to_seconds(seg.get("end", "0:0:0"))
        
        # 添加余量
        start_sec = max(0, start_sec - margin)
        end_sec = min(total_duration, end_sec + margin)
        
        duration = end_sec - start_sec

        if duration <= 0:
            continue

        if current_duration + duration <= target_duration * 1.1:
            selected.append({
                "start": _seconds_to_time(start_sec),
                "end": _seconds_to_time(end_sec),
                "reason": seg.get("reason", seg.get("content", "高分片段")),
                "score": float(seg.get("score", 0.5)),
            })
            current_duration += duration

        if current_duration >= target_duration:
            break

    # 按时间顺序排列
    selected.sort(key=lambda x: _time_to_seconds(x["start"]))

    logger.info(f"  [select] 选择 {len(selected)} 个片段, 总时长 {current_duration:.0f}s")
    return selected


def _time_to_seconds(time_str: str) -> float:
    """Convert HH:MM:SS to seconds."""
    try:
        parts = str(time_str).split(":")
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        if len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
        return float(parts[0])
    except (ValueError, TypeError):
        return 0


def _seconds_to_time(seconds: float) -> str:
    """Convert seconds to HH:MM:SS format."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"
