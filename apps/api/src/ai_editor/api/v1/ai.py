"""AI API endpoints."""

from fastapi import APIRouter, HTTPException

from ai_editor.api.deps import AIServiceDep
from ai_editor.schemas import CutRequest, CutResponse
from ai_editor.core.exceptions import NotFoundError, ProcessingError

router = APIRouter()


@router.post("/cut", response_model=CutResponse)
async def generate_cuts(
    request: CutRequest,
    ai_service: AIServiceDep,
) -> CutResponse:
    """Generate AI-powered cut suggestions."""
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

