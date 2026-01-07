"""Content scoring tool."""


def score_segment(text: str, context: str) -> float:
    """Score a segment's importance.

    Args:
        text: The segment text content.
        context: The overall context/goal.

    Returns:
        Score between 0 and 1.
    """
    # Simple heuristic scoring - actual implementation uses LLM
    score = 0.5

    # Boost for certain keywords
    important_words = ["重要", "关键", "核心", "总结", "结论", "精彩", "亮点"]
    for word in important_words:
        if word in text:
            score += 0.1

    # Penalize very short segments
    if len(text) < 10:
        score -= 0.2

    # Boost longer, substantive content
    if len(text) > 100:
        score += 0.1

    return max(0, min(1, score))

