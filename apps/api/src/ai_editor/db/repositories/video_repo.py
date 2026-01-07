"""Video repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_editor.models.video import Video


class VideoRepository:
    """Video data access repository."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, video: Video) -> Video:
        """Create a new video record."""
        self.session.add(video)
        await self.session.flush()
        return video

    async def get_by_id(self, video_id: str) -> Video | None:
        """Get video by ID."""
        result = await self.session.execute(select(Video).where(Video.id == video_id))
        return result.scalar_one_or_none()

    async def delete(self, video_id: str) -> bool:
        """Delete video by ID."""
        video = await self.get_by_id(video_id)
        if video:
            await self.session.delete(video)
            return True
        return False

