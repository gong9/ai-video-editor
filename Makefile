.PHONY: help setup dev api-dev web-dev api-install web-install api-test api-lint api-format docker-up docker-down clean

# Default target
help:
	@echo "AI Video Editor - Available Commands"
	@echo "====================================="
	@echo ""
	@echo "Setup:"
	@echo "  make setup         - Initialize development environment"
	@echo ""
	@echo "Development:"
	@echo "  make dev           - Start both frontend and backend"
	@echo "  make api-dev       - Start backend development server"
	@echo "  make web-dev       - Start frontend development server"
	@echo ""
	@echo "Backend:"
	@echo "  make api-install   - Install backend dependencies"
	@echo "  make api-test      - Run backend tests"
	@echo "  make api-lint      - Run backend linting"
	@echo "  make api-format    - Format backend code"
	@echo "  make api-migrate   - Run database migrations"
	@echo ""
	@echo "Frontend:"
	@echo "  make web-install   - Install frontend dependencies"
	@echo "  make web-build     - Build frontend for production"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-up     - Start Docker services"
	@echo "  make docker-down   - Stop Docker services"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean         - Clean build artifacts"

# Setup
setup:
	@echo "Setting up development environment..."
	cd apps/api && uv venv && uv pip install -e ".[dev]"
	cd apps/web && pnpm install
	@test -f .env || cp .env.example .env 2>/dev/null || true
	@echo "Setup complete!"

# Development (SQLite mode - no Docker needed)
dev:
	@echo "Stopping previous processes..."
	@lsof -ti:3000 | xargs kill -9 2>/dev/null || true
	@lsof -ti:8000 | xargs kill -9 2>/dev/null || true
	@sleep 1
	@echo "Starting development servers (SQLite mode)..."
	(cd apps/api && uv run uvicorn ai_editor.main:app --reload --port 8000) & \
	(cd apps/web && pnpm dev) & \
	wait

# Development with Docker (PostgreSQL + Redis)
dev-docker:
	@echo "Starting development servers with Docker..."
	@make docker-up
	@trap 'make docker-down' EXIT; \
	(cd apps/api && uv run uvicorn ai_editor.main:app --reload --port 8000) & \
	(cd apps/web && pnpm dev) & \
	wait

api-dev:
	cd apps/api && uv run uvicorn ai_editor.main:app --reload --port 8000

web-dev:
	cd apps/web && pnpm dev

# Backend
api-install:
	cd apps/api && uv venv && uv pip install -e ".[dev]"

api-test:
	cd apps/api && uv run pytest

api-lint:
	cd apps/api && uv run ruff check src tests

api-format:
	cd apps/api && uv run ruff format src tests

api-migrate:
	cd apps/api && uv run alembic upgrade head

# Frontend
web-install:
	cd apps/web && pnpm install

web-build:
	cd apps/web && pnpm run build

# Docker
docker-up:
	docker-compose -f docker/docker-compose.yml up -d

docker-down:
	docker-compose -f docker/docker-compose.yml down

# Clean
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".next" -exec rm -rf {} + 2>/dev/null || true

