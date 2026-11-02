#!/usr/bin/env bash
# Serve the built frontend (frontend/dist) from the backend on port 8000.
# Run `cd frontend && npm run build` first whenever the frontend changed.
set -euo pipefail

export PATH="${HOME}/.local/bin:${HOME}/.cargo/bin:${PATH}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
URL="http://localhost:8000"

if [[ ! -f "${ROOT_DIR}/frontend/dist/index.html" ]]; then
  echo "frontend/dist is missing. Run: cd frontend && npm run build" >&2
  exit 1
fi

# Open the browser once the backend is answering.
(
  for _ in $(seq 1 60); do
    if curl -fs "${URL}/health" >/dev/null 2>&1; then
      xdg-open "${URL}" >/dev/null 2>&1 || true
      exit 0
    fi
    sleep 0.5
  done
) &

cd "${BACKEND_DIR}"
uv sync --quiet
exec uv run python -m app.main
