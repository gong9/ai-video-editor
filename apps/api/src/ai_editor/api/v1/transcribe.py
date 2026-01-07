"""Transcribe API endpoints."""

import asyncio
import json
import logging
import traceback
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ai_editor.api.deps import TranscribeServiceDep
from ai_editor.schemas import TranscribeRequest, TranscribeResponse
from ai_editor.core.exceptions import NotFoundError, ProcessingError

logger = logging.getLogger(__name__)
router = APIRouter()


def sse_event(event: str, data: dict) -> str:
    """格式化 SSE 事件."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/stream")
async def transcribe_video_stream(
    request: TranscribeRequest,
    transcribe_service: TranscribeServiceDep,
) -> StreamingResponse:
    """SSE 流式转录视频."""

    async def generate() -> AsyncGenerator[str, None]:
        video_id = request.video_id
        logger.info(f"📥 [SSE] 收到转录请求: video_id={video_id}")

        # 发送开始事件
        yield sse_event("start", {"message": "开始转录", "video_id": video_id})

        try:
            # 发送进度：上传中
            yield sse_event("progress", {"stage": "uploading", "message": "正在上传到语音识别服务..."})

            # 执行转录
            result = await transcribe_service.transcribe(video_id)

            # 发送进度：完成
            yield sse_event("progress", {"stage": "done", "message": "转录完成"})

            # 发送结果
            yield sse_event("result", result.model_dump())

            logger.info(f"✅ [SSE] 转录成功: {len(result.segments)} 个片段")

        except NotFoundError as e:
            logger.error(f"❌ [SSE] 视频未找到: {e.message}")
            yield sse_event("error", {"message": f"视频未找到: {e.message}"})
        except ProcessingError as e:
            logger.error(f"❌ [SSE] 处理错误: {e.message}")
            yield sse_event("error", {"message": f"处理错误: {e.message}"})
        except Exception as e:
            logger.error(f"❌ [SSE] 未知错误: {type(e).__name__}: {e}")
            logger.error(f"📋 堆栈:\n{traceback.format_exc()}")
            yield sse_event("error", {"message": str(e)})

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用 nginx 缓冲
        },
    )


@router.post("", response_model=TranscribeResponse)
async def transcribe_video(
    request: TranscribeRequest,
    transcribe_service: TranscribeServiceDep,
) -> TranscribeResponse:
    """转录视频（同步版本，可能超时）."""
    logger.info(f"📥 [API] 收到转录请求: video_id={request.video_id}")
    try:
        result = await transcribe_service.transcribe(request.video_id)
        logger.info(f"✅ [API] 转录成功")
        return result
    except NotFoundError as e:
        logger.error(f"❌ [API] 视频未找到: {e.message}")
        raise HTTPException(status_code=404, detail=e.message)
    except ProcessingError as e:
        logger.error(f"❌ [API] 处理错误: {e.message}")
        raise HTTPException(status_code=500, detail=e.message)
    except Exception as e:
        logger.error(f"❌ [API] 未知错误: {type(e).__name__}: {e}")
        logger.error(f"📋 堆栈信息:\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{video_id}", response_model=TranscribeResponse)
async def get_transcription(
    video_id: str,
    transcribe_service: TranscribeServiceDep,
) -> TranscribeResponse:
    """Get existing transcription for a video."""
    result = await transcribe_service.get_transcription(video_id)
    if not result:
        raise HTTPException(status_code=404, detail="Transcription not found")
    return result

