"""Video model."""

from sqlalchemy import String, Integer, Float
from sqlalchemy.orm import Mapped, mapped_column

from ai_editor.db.base import Base, TimestampMixin


class Video(Base, TimestampMixin):
    """Video database model."""

    __tablename__ = "videos"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    original_filename: Mapped[str] = mapped_column(String(255))
    size: Mapped[int] = mapped_column(Integer)
    duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fps: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="uploaded")

