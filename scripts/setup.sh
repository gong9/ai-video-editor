#!/bin/bash
set -e

echo "Setting up AI Video Editor development environment..."

# Check prerequisites
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is required but not installed."; exit 1; }
command -v uv >/dev/null 2>&1 || { echo "uv is required. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"; exit 1; }
command -v bun >/dev/null 2>&1 || { echo "bun is required. Install with: curl -fsSL https://bun.sh/install | bash"; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "Docker is required but not installed."; exit 1; }

# Setup backend
echo "Setting up backend..."
cd apps/api
uv venv
uv pip install -e ".[dev]"
cd ../..

# Setup frontend (if exists)
if [ -d "apps/web" ] && [ -f "apps/web/package.json" ]; then
    echo "Setting up frontend..."
    cd apps/web
    bun install
    cd ../..
fi

# Copy environment file
if [ ! -f ".env" ]; then
    cp apps/api/env.example .env
    echo "Created .env file. Please update OPENAI_API_KEY."
fi

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Update .env with your OPENAI_API_KEY"
echo "2. Run 'make docker-up' to start PostgreSQL and Redis"
echo "3. Run 'make dev' to start the development servers"

