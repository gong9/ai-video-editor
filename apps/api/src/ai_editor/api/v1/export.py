"""Export API endpoints."""

import json
import logging
import traceback
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, StreamingResponse

from ai_editor.api.deps import ExportServiceDep
from ai_editor.schemas import ExportRequest, ExportResponse, ExportStatus
from ai_editor.core.exceptions import NotFoundError, ProcessingError
from ai_editor.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter()


def sse_event(event: str, data: dict) -> str:
    """格式化 SSE 事件."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/download/{job_id}")
async def download_export(job_id: str) -> FileResponse:
    """Download exported video file."""
    settings = get_settings()
    # Try common extensions
    for ext in [".mp4", ".webm"]:
        file_path = settings.upload_dir / "exports" / f"{job_id}{ext}"
        if file_path.exists():
            return FileResponse(
                path=str(file_path),
                media_type="video/mp4",
                filename=f"export_{job_id}{ext}",
            )
    raise HTTPException(status_code=404, detail="Export file not found")


@router.post("/stream")
async def create_export_stream(
    request: ExportRequest,
    export_service: ExportServiceDep,
) -> StreamingResponse:
    """SSE 流式导出视频."""

    async def generate() -> AsyncGenerator[str, None]:
        video_id = request.video_id
        logger.info(f"📥 [SSE] 收到导出请求: video_id={video_id}, cuts={len(request.cuts)}")

        # 发送开始事件
        yield sse_event("start", {
            "message": "开始导出视频",
            "video_id": video_id,
            "cuts_count": len(request.cuts),
            "format": request.format,
            "quality": request.quality,
        })

        try:
            # 发送进度：处理中
            yield sse_event("progress", {"stage": "processing", "message": "正在处理视频片段...", "percent": 10})

            # 执行导出
            result = await export_service.create_export(
                video_id=video_id,
                cuts=request.cuts,
                format=request.format,
                quality=request.quality,
            )

            # 发送进度：完成
            yield sse_event("progress", {"stage": "done", "message": "导出完成", "percent": 100})

            # 发送结果
            yield sse_event("result", result.model_dump())

            logger.info(f"✅ [SSE] 导出成功: job_id={result.job_id}")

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


@router.post("", response_model=ExportResponse)
async def create_export(
    request: ExportRequest,
    export_service: ExportServiceDep,
) -> ExportResponse:
    """Create an export job (同步版本，可能超时)."""
    try:
        result = await export_service.create_export(
            video_id=request.video_id,
            cuts=request.cuts,
            format=request.format,
            quality=request.quality,
        )
        return result
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except ProcessingError as e:
        raise HTTPException(status_code=500, detail=e.message)


@router.get("/{job_id}", response_model=ExportStatus)
async def get_export_status(
    job_id: str,
    export_service: ExportServiceDep,
) -> ExportStatus:
    """Get export job status."""
    result = await export_service.get_status(job_id)
    if not result:
        raise HTTPException(status_code=404, detail="Export job not found")
    return result
