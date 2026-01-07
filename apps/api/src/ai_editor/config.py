"""Application configuration."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_name: str = "AI Video Editor"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: Literal["development", "staging", "production"] = "development"

    # API
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:3000"]

    # Database (SQLite for dev, PostgreSQL for prod)
    database_url: str = "sqlite+aiosqlite:///./ai_editor.db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Storage
    upload_dir: Path = Path("uploads")
    max_upload_size: int = 500 * 1024 * 1024  # 500MB

    # OpenAI
    openai_api_key: str = ""
    openai_api_base: str | None = None

    # Whisper
    whisper_model: str = "whisper-1"

    # FFmpeg
    ffmpeg_path: str = "ffmpeg"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()

