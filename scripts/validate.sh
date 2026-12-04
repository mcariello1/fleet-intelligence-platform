#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest "$@"
uv run --locked python scripts/export_schemas.py --check
uv run --locked python scripts/check_requirements.py
uv run --locked python scripts/check_boundaries.py
uv build --no-build-isolation
uv run --locked python scripts/smoke_wheel.py
npm ci --prefix frontend
npm test --prefix frontend
npm run build --prefix frontend
git diff --check
