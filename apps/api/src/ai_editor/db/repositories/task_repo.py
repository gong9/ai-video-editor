"""Task repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_editor.models.task import Task


class TaskRepository:
    """Task data access repository."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, task: Task) -> Task:
        """Create a new task record."""
        self.session.add(task)
        await self.session.flush()
        return task

    async def get_by_id(self, task_id: str) -> Task | None:
        """Get task by ID."""
        result = await self.session.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()

    async def update_status(self, task_id: str, status: str, progress: int = 0) -> Task | None:
        """Update task status."""
        task = await self.get_by_id(task_id)
        if task:
            task.status = status
            task.progress = progress
            await self.session.flush()
        return task

