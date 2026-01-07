# AI Video Editor

AI 智能视频剪辑 MVP - 上传视频，输入目标时长，AI 自动剪辑。

## 技术栈

- **前端**: Next.js 14 (OpenCut Fork)
- **后端**: FastAPI + Python 3.12
- **AI**: Deep Agents + OpenAI
- **存储**: PostgreSQL + Redis
- **视频处理**: FFmpeg + Whisper

## 快速开始

### 1. 环境准备

```bash
# 安装依赖
make setup

# 配置环境变量
cp .env.example .env
# 编辑 .env 设置 OPENAI_API_KEY
```

### 2. 启动服务

```bash
make dev
```

### 3. 访问

- 前端: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs

## 项目结构

```
ai-video-editor/
├── apps/
│   ├── api/          # Python 后端
│   └── web/          # Next.js 前端
├── docker/           # Docker 配置
├── docs/             # 文档
├── scripts/          # 脚本
└── Makefile          # 常用命令
```

## API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/upload` | POST | 上传视频 |
| `/api/v1/transcribe` | POST | 语音转文字 |
| `/api/v1/ai/cut` | POST | AI 生成剪辑方案 |
| `/api/v1/export` | POST | 导出视频 |

## 常用命令

```bash
make help          # 查看所有命令
make dev           # 启动开发服务器
make api-test      # 运行后端测试
make api-lint      # 代码检查
make docker-up     # 启动 Docker
make docker-down   # 停止 Docker
```

## License

MIT

