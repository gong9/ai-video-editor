#!/bin/bash
set -e

echo "Starting AI Video Editor development environment..."

# Start Docker services
docker-compose -f docker/docker-compose.yml up -d

# Wait for services
echo "Waiting for services to be ready..."
sleep 3

# Start backend
echo "Starting backend..."
cd apps/api
uv run uvicorn ai_editor.main:app --reload --port 8000 &
API_PID=$!

# Start frontend
echo "Starting frontend..."
cd ../web
bun dev &
WEB_PID=$!

# Cleanup on exit
trap "kill $API_PID $WEB_PID 2>/dev/null; docker-compose -f ../../docker/docker-compose.yml down" EXIT

echo ""
echo "========================================"
echo "AI Video Editor is running!"
echo "Frontend: http://localhost:3000"
echo "Backend:  http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"
echo "========================================"
echo ""
echo "Press Ctrl+C to stop all services"

wait

