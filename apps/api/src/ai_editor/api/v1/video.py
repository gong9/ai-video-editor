"""Video streaming endpoint."""

import os
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Header, Response
from fastapi.responses import StreamingResponse

from ai_editor.config import get_settings

router = APIRouter()
settings = get_settings()


def get_video_path(video_id: str) -> Path:
    """Get the path to a video file."""
    video_path = settings.upload_dir / f"{video_id}.mp4"
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Video not found")
    return video_path


def ranged_file_sender(
    file_path: Path,
    start: int,
    end: int,
    chunk_size: int = 1024 * 1024,  # 1MB chunks
):
    """Generator that yields chunks of a file for range requests."""
    with open(file_path, "rb") as f:
        f.seek(start)
        remaining = end - start + 1
        while remaining > 0:
            chunk = f.read(min(chunk_size, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


@router.get("/{video_id}/stream")
async def stream_video(
    video_id: str,
    range: Annotated[str | None, Header()] = None,
):
    """
    Stream video with Range request support for seeking.
    
    Supports partial content (HTTP 206) for video seeking.
    """
    video_path = get_video_path(video_id)
    file_size = os.path.getsize(video_path)
    
    # Default: return full file
    start = 0
    end = file_size - 1
    
    # Parse Range header
    if range:
        try:
            range_spec = range.replace("bytes=", "")
            range_parts = range_spec.split("-")
            start = int(range_parts[0]) if range_parts[0] else 0
            end = int(range_parts[1]) if range_parts[1] else file_size - 1
        except (ValueError, IndexError):
            raise HTTPException(status_code=416, detail="Invalid range")
    
    # Validate range
    if start >= file_size or end >= file_size or start > end:
        raise HTTPException(
            status_code=416,
            detail="Range not satisfiable",
            headers={"Content-Range": f"bytes */{file_size}"},
        )
    
    content_length = end - start + 1
    
    headers = {
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Accept-Ranges": "bytes",
        "Content-Length": str(content_length),
        "Content-Type": "video/mp4",
    }
    
    # Return partial content for range requests
    if range:
        return StreamingResponse(
            ranged_file_sender(video_path, start, end),
            status_code=206,
            headers=headers,
            media_type="video/mp4",
        )
    
    # Return full file for non-range requests
    return StreamingResponse(
        ranged_file_sender(video_path, start, end),
        status_code=200,
        headers=headers,
        media_type="video/mp4",
    )


@router.head("/{video_id}/stream")
async def head_video(video_id: str):
    """
    HEAD request for video metadata.
    
    Used by video players to get file size before streaming.
    """
    video_path = get_video_path(video_id)
    file_size = os.path.getsize(video_path)
    
    return Response(
        headers={
            "Accept-Ranges": "bytes",
            "Content-Length": str(file_size),
            "Content-Type": "video/mp4",
        }
    )

