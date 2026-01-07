#!/bin/bash
set -e

echo "Deploying AI Video Editor..."

# Build and start production containers
docker-compose -f docker/docker-compose.prod.yml build
docker-compose -f docker/docker-compose.prod.yml up -d

echo "Deployment complete!"
echo "Application is running at http://localhost"

