"""Video cutting tool."""


def calculate_cuts(
    segments: list[dict[str, str]],
    target_duration: int,
    total_duration: float,
) -> list[dict[str, str]]:
    """Calculate which segments to include based on target duration.

    Args:
        segments: List of segments with start, end, and score.
        target_duration: Target duration in seconds.
        total_duration: Total video duration.

    Returns:
        List of segments to keep.
    """
    # Sort by score (importance)
    sorted_segments = sorted(segments, key=lambda x: x.get("score", 0), reverse=True)

    # Select segments until we reach target duration
    selected = []
    current_duration = 0

    for seg in sorted_segments:
        start = _time_to_seconds(seg["start"])
        end = _time_to_seconds(seg["end"])
        duration = end - start

        if current_duration + duration <= target_duration:
            selected.append(seg)
            current_duration += duration

        if current_duration >= target_duration:
            break

    # Sort by start time for proper ordering
    selected.sort(key=lambda x: _time_to_seconds(x["start"]))

    return selected


def _time_to_seconds(time_str: str) -> float:
    """Convert HH:MM:SS to seconds."""
    parts = time_str.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    return float(parts[0])

