# Validation results

Sprint 01 results will be appended from actual command executions. No remote CI, live providers, domain evaluation or performance benchmark has run.

## Increment 01

`python3 scripts/check_requirements.py`: PASS; baseline hash unchanged, 28 requirement mappings and 10 amendments. `git diff --check`: PASS.

## Increment 02

Python 3.12.16, uv 0.13.12. `uv sync --locked --offline`, Ruff check/format, strict mypy, pytest, requirements check, import-boundary check, `uv build --no-build-isolation --offline`, and isolated wheel smoke: PASS. Pytest: 14 passed in 0.05s, zero failures. Package coverage: 100% of one executable statement, no domain implementation. Wheel inspected: only package and distribution metadata included; source archive inspected: no local tools/cache/secrets.

Observed setup failures: sandbox DNS blocked pip/uv downloads; approved network reruns succeeded. Initial Hatchling 1.30.0 was yanked; replaced with 1.33.0. Initial Ruff preparation reported import ordering and a long line; automatic import fix and formatting resolved both. Build warned cache was inside source tree; archive inspection confirmed exclusion. No unresolved Python validation failure.

## Increment 03

Node 26.10.0, npm 11.19.1. `npm ci --prefix frontend --offline --cache "$PWD/.cache/npm"`: PASS. `npm test --prefix frontend`: 2 passed, zero failed (Vitest reported 370ms). `npm run build --prefix frontend`: TypeScript and Vite passed (Vite reported 296ms). Python regression: 14 passed in 0.04s; requirements check and diff whitespace check passed. npm install audit reported zero vulnerabilities at installation time; this is not a guarantee against undiscovered vulnerabilities.

Setup failure: sandbox npm DNS ENOTFOUND; approved network retry succeeded. npm warned about unapproved optional fsevents install script; no script approval was granted, and tests/build passed without it. Frontend coverage and real-browser E2E were not measured/run.
