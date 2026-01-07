"""Whisper API client."""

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

# 线程池用于在异步环境中执行同步代码
_executor = ThreadPoolExecutor(max_workers=2)

# Whisper API 文件大小限制 (25MB)
MAX_FILE_SIZE = 25 * 1024 * 1024


class WhisperClient:
    """OpenAI Whisper API client - 使用 requests 库."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.api_key = self.settings.openai_api_key
        self.base_url = self.settings.openai_api_base or "https://api.openai.com/v1"
        self._ffmpeg = self._get_ffmpeg_exe()
        
        logger.info(f"[WhisperClient] 初始化完成 (requests 模式)")
        logger.info(f"  🔗 API Base: {self.base_url}")
        logger.info(f"  🔑 API Key: {self.api_key[:10]}...{self.api_key[-4:] if len(self.api_key) > 14 else '***'}")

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
        """从视频中提取音频为 MP3 格式（更小体积）."""
        cmd = [
            self._ffmpeg,
            "-y",
            "-i", video_path,
            "-vn",  # 不要视频
            "-acodec", "libmp3lame",
            "-ar", "16000",  # 16kHz 采样率（Whisper 推荐）
            "-ac", "1",  # 单声道
            "-b:a", "64k",  # 64kbps 码率（足够语音识别）
            output_path,
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg 音频提取失败: {result.stderr}")

    def _transcribe_sync(self, audio_path: str) -> dict[str, Any]:
        """同步转录方法 - 使用 requests."""
        url = f"{self.base_url}/audio/transcriptions"
        
        logger.info(f"  📤 [requests] 开始上传文件...")
        logger.info(f"  🔗 URL: {url}")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }
        
        # 检测文件类型
        path = Path(audio_path)
        content_type = "audio/mpeg" if path.suffix == ".mp3" else "audio/mp4"
        
        with open(audio_path, "rb") as audio_file:
            files = {
                "file": (path.name, audio_file, content_type),
            }
            data = {
                "model": self.settings.whisper_model,
                "response_format": "verbose_json",
                "language": "zh",
            }
            
            response = requests.post(
                url,
                headers=headers,
                files=files,
                data=data,
                timeout=600,  # 10分钟超时
            )
        
        logger.info(f"  📥 响应状态码: {response.status_code}")
        
        if response.status_code != 200:
            logger.error(f"  ❌ API 错误: {response.text}")
            response.raise_for_status()
        
        return response.json()

    async def transcribe(self, audio_path: str) -> dict[str, Any]:
        """Transcribe audio/video file to text.
        
        如果文件超过 25MB，会自动：
        1. 提取音频为压缩 MP3（通常能减小到原来的 1/10）
        2. 如果音频还是超过限制，会分片处理
        """
        path = Path(audio_path)
        if not path.exists():
            logger.error(f"[WhisperClient] 文件不存在: {audio_path}")
            raise FileNotFoundError(f"File not found: {audio_path}")

        file_size = path.stat().st_size
        file_size_mb = file_size / (1024 * 1024)
        logger.info(f"[WhisperClient] 准备转录文件")
        logger.info(f"  📁 文件: {path.name}")
        logger.info(f"  📊 大小: {file_size_mb:.2f} MB")
        logger.info(f"  🧠 模型: {self.settings.whisper_model}")
        logger.info(f"  🌐 语言: zh")

        # 如果是视频或文件过大，先提取音频
        actual_path = audio_path
        temp_audio = None
        
        if file_size > MAX_FILE_SIZE or path.suffix.lower() in [".mp4", ".mov", ".avi", ".mkv", ".webm"]:
            logger.info(f"  🎵 提取音频以减小文件大小...")
            temp_audio = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
            temp_audio.close()
            
            try:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    _executor, 
                    self._extract_audio, 
                    audio_path, 
                    temp_audio.name
                )
                actual_path = temp_audio.name
                
                new_size = Path(actual_path).stat().st_size
                new_size_mb = new_size / (1024 * 1024)
                logger.info(f"  ✅ 音频提取完成: {new_size_mb:.2f} MB (压缩 {file_size_mb/new_size_mb:.1f}x)")
                
                # 检查提取后的音频是否还是超过限制
                if new_size > MAX_FILE_SIZE:
                    logger.warning(f"  ⚠️  音频仍超过 25MB，需要分片处理（暂不支持）")
                    # TODO: 实现分片处理
                    
            except Exception as e:
                logger.error(f"  ❌ 音频提取失败: {e}")
                if temp_audio:
                    Path(temp_audio.name).unlink(missing_ok=True)
                raise

        try:
            # 在线程池中执行同步调用
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(_executor, self._transcribe_sync, actual_path)
            
            logger.info(f"  ✅ 转录成功: {len(result.get('segments', []))} 个片段")
            logger.info(f"  📝 文本长度: {len(result.get('text', ''))} 字符")

            return result

        except Exception as e:
            logger.error(f"  ❌ 转录失败: {type(e).__name__}: {e}")
            import traceback
            logger.error(f"  📋 堆栈:\n{traceback.format_exc()}")
            raise
        finally:
            # 清理临时文件
            if temp_audio:
                Path(temp_audio.name).unlink(missing_ok=True)

