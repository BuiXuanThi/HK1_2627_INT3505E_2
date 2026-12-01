#!/usr/bin/env bash
set -euo pipefail
TAG="${1:-latest}"
IMAGE="ghcr.io/<owner>/th41-api:$TAG"
docker pull "$IMAGE"
docker stop api || true
docker rm api || true
docker run -d --name api -p 8000:8000 --restart unless-stopped "$IMAGE"
echo "Deployed $IMAGE"
