"""ASR (Automatic Speech Recognition) client.

使用 OpenAI Whisper API 进行语音识别。
"""

import asyncio
import logging
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import requests

from ai_editor.config import get_settings

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=2)


class WhisperClient:
    """OpenAI Whisper ASR 客户端."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.api_key = self.settings.openai_api_key
        self.base_url = self.settings.openai_api_base or "https://api.openai.com/v1"
        self.model = self.settings.whisper_model
        self._ffmpeg = self._get_ffmpeg_exe()

        logger.info(f"[WhisperASR] 初始化完成")
        logger.info(f"  🔗 API Base: {self.base_url}")
        logger.info(f"  🧠 模型: {self.model}")

    def _get_ffmpeg_exe(self) -> str:
        """获取 ffmpeg 路径."""
        import shutil

        system_ffmpeg = shutil.which("ffmpeg")
        if system_ffmpeg:
            return system_ffmpeg
        try:
            import imageio_ffmpeg

            return imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            return "ffmpeg"

    def _extract_audio(self, video_path: str, output_path: str) -> None:
        """从视频中提取音频为 MP3 格式（压缩后更小）."""
        cmd = [
            self._ffmpeg,
            "-y",
            "-i",
            video_path,
            "-vn",
            "-acodec",
            "libmp3lame",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-b:a",
            "64k",
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg 失败: {result.stderr}")

    def _transcribe_sync(self, audio_path: str) -> dict[str, Any]:
        """同步调用 Whisper API."""
        url = f"{self.base_url}/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self.api_key}"}

        path = Path(audio_path)
        content_type = "audio/mpeg" if path.suffix == ".mp3" else "audio/mp4"

        logger.info(f"  📤 调用 Whisper API...")

        with open(audio_path, "rb") as f:
            files = {"file": (path.name, f, content_type)}
            data = {
                "model": self.model,
                "response_format": "verbose_json",
                "language": "zh",
            }
            response = requests.post(
                url, headers=headers, files=files, data=data, timeout=600
            )

        if response.status_code != 200:
            raise RuntimeError(f"Whisper API 错误: {response.text}")

        return response.json()

    async def transcribe(self, audio_path: str) -> dict[str, Any]:
        """转录音频/视频文件."""
        path = Path(audio_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {audio_path}")

        file_size = path.stat().st_size
        file_size_mb = file_size / (1024 * 1024)

        logger.info(f"[WhisperASR] 准备转录文件")
        logger.info(f"  📁 文件: {path.name}")
        logger.info(f"  📊 大小: {file_size_mb:.2f} MB")

        actual_path = audio_path
        temp_audio = None

        # 视频文件或大文件先提取/压缩音频（Whisper 限制 25MB）
        if file_size > 25 * 1024 * 1024 or path.suffix.lower() in [
            ".mp4",
            ".mov",
            ".avi",
            ".mkv",
            ".webm",
        ]:
            logger.info(f"  🎵 提取并压缩音频...")
            temp_audio = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
            temp_audio.close()

            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                _executor, self._extract_audio, audio_path, temp_audio.name
            )
            actual_path = temp_audio.name

            new_size_mb = Path(actual_path).stat().st_size / (1024 * 1024)
            logger.info(f"  ✅ 音频处理完成: {new_size_mb:.2f} MB")

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                _executor, self._transcribe_sync, actual_path
            )

            segments = result.get("segments", [])
            text = result.get("text", "")

            logger.info(f"  ✅ 转录成功: {len(segments)} 个片段")
            logger.info(f"  📝 文本长度: {len(text)} 字符")

            return result
        finally:
            if temp_audio:
                Path(temp_audio.name).unlink(missing_ok=True)


def get_asr_client() -> WhisperClient:
    """获取 ASR 客户端."""
    return WhisperClient()
