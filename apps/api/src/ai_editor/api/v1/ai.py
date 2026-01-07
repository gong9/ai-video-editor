"""AI API endpoints."""

import json
import logging
import traceback
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ai_editor.api.deps import AIServiceDep
from ai_editor.schemas import CutRequest, CutResponse
from ai_editor.core.exceptions import NotFoundError, ProcessingError

logger = logging.getLogger(__name__)
router = APIRouter()


def sse_event(event: str, data: dict) -> str:
    """格式化 SSE 事件."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/cut/stream")
async def generate_cuts_stream(
    request: CutRequest,
    ai_service: AIServiceDep,
) -> StreamingResponse:
    """SSE 流式 AI 智能剪辑."""

    async def generate() -> AsyncGenerator[str, None]:
        video_id = request.video_id
        logger.info(f"📥 [SSE] 收到 AI 剪辑请求: video_id={video_id}")

        # 发送开始事件
        yield sse_event("start", {
            "message": "开始 AI 智能剪辑",
            "video_id": video_id,
            "target_duration": request.target_duration,
            "style": request.style,
        })

        try:
            # 发送进度：分析中
            yield sse_event("progress", {"stage": "analyzing", "message": "正在分析视频内容..."})

            # 执行 AI 剪辑
            result = await ai_service.generate_cuts(
                video_id=video_id,
                target_duration=request.target_duration,
                style=request.style,
                instructions=request.instructions,
            )

            # 发送进度：完成
            yield sse_event("progress", {"stage": "done", "message": "AI 剪辑完成"})

            # 发送结果
            yield sse_event("result", result.model_dump())

            logger.info(f"✅ [SSE] AI 剪辑成功: {len(result.cuts)} 个片段")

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


@router.post("/cut", response_model=CutResponse)
async def generate_cuts(
    request: CutRequest,
    ai_service: AIServiceDep,
) -> CutResponse:
    """Generate AI-powered cut suggestions (同步版本，可能超时)."""
    try:
        result = await ai_service.generate_cuts(
            video_id=request.video_id,
            target_duration=request.target_duration,
            style=request.style,
            instructions=request.instructions,
        )
        return result
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except ProcessingError as e:
        raise HTTPException(status_code=500, detail=e.message)
