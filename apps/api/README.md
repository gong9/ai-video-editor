# AI Video Editor API

FastAPI 后端服务，提供视频上传、转写、AI 剪辑和导出功能。

## 开发

```bash
# 安装依赖
uv venv && uv pip install -e ".[dev]"

# 启动开发服务器
uv run uvicorn ai_editor.main:app --reload

# 运行测试
uv run pytest

# 代码检查
uv run ruff check src
```

## API 端点

- `POST /api/v1/upload` - 上传视频
- `POST /api/v1/transcribe` - 语音转文字
- `POST /api/v1/ai/cut` - AI 剪辑
- `POST /api/v1/export` - 导出视频

