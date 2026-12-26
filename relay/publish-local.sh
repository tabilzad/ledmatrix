#!/usr/bin/env bash
# Build the relay image and push it to your own registry (e.g. a self-hosted one on the LAN).
#   REGISTRY=registry.example.lan relay/publish-local.sh              build with the layer cache, push
#   REGISTRY=registry.example.lan relay/publish-local.sh --no-cache   full rebuild (base-image updates)
# Tags: :latest and :<git short sha>. PLATFORM (default linux/amd64) for other servers, e.g.
# PLATFORM=linux/arm64. No registry? `docker compose up -d --build` in relay/ builds it locally.
set -euo pipefail

REGISTRY="${REGISTRY:?set REGISTRY to your registry, e.g. REGISTRY=registry.example.lan $0}"
PLATFORM="${PLATFORM:-linux/amd64}"
IMAGE="ledmatrix-relay"
cd "$(dirname "$0")/.."                      # repo root: the build needs ledwire/ and relay/

SHA="$(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
DIRTY="$(git status --porcelain -- ledwire relay 2>/dev/null | head -1)"
[[ -n "$DIRTY" ]] && SHA="${SHA}-dirty"
CREATED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

echo "==> ${REGISTRY}/${IMAGE}:latest and :${SHA}"
docker build ${1:+"$1"} \
  --platform "${PLATFORM}" \
  --label "org.opencontainers.image.title=${IMAGE}" \
  --label "org.opencontainers.image.revision=$(git rev-parse HEAD 2>/dev/null || true)" \
  --label "org.opencontainers.image.created=${CREATED}" \
  -f relay/Dockerfile \
  -t "${REGISTRY}/${IMAGE}:latest" -t "${REGISTRY}/${IMAGE}:${SHA}" \
  .
docker push "${REGISTRY}/${IMAGE}:latest"
docker push "${REGISTRY}/${IMAGE}:${SHA}"
echo "published ${REGISTRY}/${IMAGE}:latest (${SHA})"
