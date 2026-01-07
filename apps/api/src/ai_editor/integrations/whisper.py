"""Whisper API client."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import requests

from ai_editor.config import get_settings

logger = logging.getLogger(__name__)

# 线程池用于在异步环境中执行同步代码
_executor = ThreadPoolExecutor(max_workers=2)


class WhisperClient:
    """OpenAI Whisper API client - 使用 requests 库."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.api_key = self.settings.openai_api_key
        self.base_url = self.settings.openai_api_base or "https://api.openai.com/v1"
        
        logger.info(f"[WhisperClient] 初始化完成 (requests 模式)")
        logger.info(f"  🔗 API Base: {self.base_url}")
        logger.info(f"  🔑 API Key: {self.api_key[:10]}...{self.api_key[-4:] if len(self.api_key) > 14 else '***'}")

    def _transcribe_sync(self, audio_path: str) -> dict[str, Any]:
        """同步转录方法 - 使用 requests."""
        url = f"{self.base_url}/audio/transcriptions"
        
        logger.info(f"  📤 [requests] 开始上传文件...")
        logger.info(f"  🔗 URL: {url}")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }
        
        with open(audio_path, "rb") as audio_file:
            files = {
                "file": (Path(audio_path).name, audio_file, "audio/mp4"),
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
        """Transcribe audio file to text."""
        path = Path(audio_path)
        if not path.exists():
            logger.error(f"[WhisperClient] 文件不存在: {audio_path}")
            raise FileNotFoundError(f"File not found: {audio_path}")

        file_size_mb = path.stat().st_size / (1024 * 1024)
        logger.info(f"[WhisperClient] 准备转录文件")
        logger.info(f"  📁 文件: {path.name}")
        logger.info(f"  📊 大小: {file_size_mb:.2f} MB")

        if file_size_mb > 25:
            logger.warning(f"  ⚠️  文件超过 25MB 限制，可能需要分段处理")

        logger.info(f"  🧠 模型: {self.settings.whisper_model}")
        logger.info(f"  🌐 语言: zh")

        try:
            # 在线程池中执行同步调用
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(_executor, self._transcribe_sync, audio_path)
            
            logger.info(f"  ✅ 转录成功: {len(result.get('segments', []))} 个片段")
            logger.info(f"  📝 文本长度: {len(result.get('text', ''))} 字符")

            return result

        except Exception as e:
            logger.error(f"  ❌ 转录失败: {type(e).__name__}: {e}")
            import traceback
            logger.error(f"  📋 堆栈:\n{traceback.format_exc()}")
            raise

