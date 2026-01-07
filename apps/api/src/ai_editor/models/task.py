"""Task model."""

from sqlalchemy import String, Integer, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from ai_editor.db.base import Base, TimestampMixin


class Task(Base, TimestampMixin):
    """Task database model for async jobs."""

    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    video_id: Mapped[str] = mapped_column(String(50), ForeignKey("videos.id"))
    task_type: Mapped[str] = mapped_column(String(50))  # transcribe, export
    status: Mapped[str] = mapped_column(String(20), default="pending")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    result: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

