"""AI schemas."""

from typing import Literal

from pydantic import BaseModel


class CutSegment(BaseModel):
    """A segment to keep in the final video."""

    start: str  # "00:01:23"
    end: str  # "00:02:45"
    reason: str  # Why this segment was selected
    score: float = 1.0  # Importance score 0-1


class CutRequest(BaseModel):
    """AI cut request."""

    video_id: str
    target_duration: str  # "3min", "5min", "10min"
    style: Literal["highlights", "summary", "compact"] = "highlights"
    instructions: str | None = None  # Additional user instructions


class CutResponse(BaseModel):
    """AI cut response."""

    video_id: str
    cuts: list[CutSegment]
    estimated_duration: str  # "3:12"
    original_duration: str  # "30:00"
    compression_ratio: float  # 0.1 means 10% of original

