"""Transcribe schemas."""

from pydantic import BaseModel


class TranscriptSegment(BaseModel):
    """A segment of transcription."""

    start: str  # "00:01:23"
    end: str  # "00:01:45"
    text: str


class TranscribeRequest(BaseModel):
    """Transcribe request."""

    video_id: str


class TranscribeResponse(BaseModel):
    """Transcribe response."""

    video_id: str
    segments: list[TranscriptSegment]
    full_text: str
    language: str = "zh"
    duration: float

