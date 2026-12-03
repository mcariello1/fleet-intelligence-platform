# Fleet Failure Intelligence Platform

Independent proof of concept for synthetic autonomous fleet failure investigation. Sprint 01 establishes tooling only; no telemetry analysis, simulation or live LLM integrations are implemented.

Requirements: preserved [v1.0](config/REQUIREMENTS.md), approved [v1.1 amendment](config/REQUIREMENTS_v1.1.md), [roadmap](docs/ROADMAP.md), [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md), [traceability](docs/TRACEABILITY.md), [validation](docs/VALIDATION_RESULTS.md), and [development log](docs/DEVELOPMENT_LOG.md).

Setup commands will be documented as each foundation increment is validated. Never commit credentials; `.env.example` contains no values. No credentials are needed for Sprint 01.

## Python setup

Use Python 3.12.16 and uv 0.13.12. From the repository root, bootstrap uv into an ignored local environment (an existing Python 3 interpreter is sufficient):

```sh
python3 -m venv .tools/uv-bootstrap
.tools/uv-bootstrap/bin/python -m pip install uv==0.13.12
export PATH="$PWD/.tools/uv-bootstrap/bin:$PATH"
export UV_PYTHON_INSTALL_DIR="$PWD/.tools/python"
export UV_PYTHON_BIN_DIR="$PWD/.tools/bin"
export UV_CACHE_DIR="$PWD/.cache/uv"
uv python install
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
uv run --locked python scripts/check_requirements.py
uv run --locked python scripts/check_boundaries.py
uv build --no-build-isolation
```

The build backend is also locked in the development group so `--no-build-isolation` uses the resolved environment. Coverage is reported in the terminal and `coverage.xml` (ignored). Initial coverage covers namespace scaffolding only; it makes no claim about domain functionality. Tests require no credentials. Update dependency versions deliberately and commit the lockfile; CI uses `--locked` to reject drift.

The architecture import guard checks static imports, including relative imports. It is not a security sandbox and cannot prove dynamic import or runtime data isolation.

After building, run `uv run --locked python scripts/smoke_wheel.py` to verify wheel installation outside the repository.

## Frontend setup

Use Node 26.10.0 (`.node-version`) and npm 11.19.1, matching the locally validated runtime. From the repository root:

```sh
npm ci --prefix frontend
npm test --prefix frontend
npm run build --prefix frontend
npm run dev --prefix frontend
```

The development server binds to localhost. The page shows only a synthetic-data foundation message; it has no API calls or fleet data. Dependencies are exact and recorded in `frontend/package-lock.json`. Do not place credentials in any `VITE_*` variable: those variables are exposed to the browser. Component tests run in jsdom; they are not browser end-to-end tests.

## Full local validation and CI

With uv on PATH and the Python environment variables above set, run `bash scripts/validate.sh`. This stops at the first failed command. For cached offline verification, set `UV_OFFLINE=1`, `npm_config_offline=true`, and `npm_config_cache="$PWD/.cache/npm"`.

GitHub Actions is configured for push, pull request and manual runs with Python, frontend, and workflow/secret-check jobs. Actions are pinned to verified upstream commit IDs; validation-tool downloads use pinned SHA-256 checksums. The workflow uses read-only repository permissions and requires no provider keys. CI configuration is not evidence of a successful hosted run. The repository is published on GitHub; foundation CI passed on main and the Sprint 02 branch at 265cf0d. Required checks and a deliberately failing PR remain phase-13 gates.

Additional local checks (tools installed separately):

```sh
actionlint -shellcheck="" -pyflakes=""
gitleaks git --redact --no-banner .
```

Tool versions and macOS download checksums are in `config/validation-tools.json`; Linux CI download checksums are in the workflow. actionlint validates workflow structure/expressions; optional shellcheck/pyflakes integrations are disabled consistently locally and in CI. Gitleaks reports are redacted. No secrets were added to configuration files.

Official tooling references: [uv GitHub Actions](https://docs.astral.sh/uv/guides/integration/github/), [Vite setup](https://vite.dev/guide/), [actionlint](https://github.com/rhysd/actionlint), [Gitleaks](https://github.com/gitleaks/gitleaks).
