# 部署文档

## 本地开发

```bash
# 1. 克隆项目
git clone <repo>
cd ai-video-editor

# 2. 安装依赖
make setup

# 3. 配置环境变量
cp apps/api/env.example .env
# 编辑 .env 设置 OPENAI_API_KEY

# 4. 启动服务
make docker-up
make dev
```

## Docker 部署

```bash
# 构建并启动
./scripts/deploy.sh

# 或手动执行
docker-compose -f docker/docker-compose.prod.yml up -d
```

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DEBUG` | 调试模式 | `false` |
| `DATABASE_URL` | PostgreSQL 连接 | - |
| `REDIS_URL` | Redis 连接 | - |
| `OPENAI_API_KEY` | OpenAI API Key | - |
| `OPENAI_API_BASE` | API Base URL | - |

## 系统要求

- Python 3.11+
- Node.js 18+ / Bun
- Docker & Docker Compose
- FFmpeg
- 4GB+ RAM
- 10GB+ 磁盘空间

