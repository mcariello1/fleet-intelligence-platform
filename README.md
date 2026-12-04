# Fleet Failure Intelligence Platform

Independent proof of concept for synthetic autonomous fleet failure investigation. Sprint 02 adds validated synthetic telemetry ingestion and PostgreSQL persistence with isolated truth access. Simulation, telemetry analysis and live LLM integrations remain future work.

Requirements: preserved [v1.0](config/REQUIREMENTS.md), approved [v1.1 amendment](config/REQUIREMENTS_v1.1.md), [roadmap](docs/ROADMAP.md), [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md), [traceability](docs/TRACEABILITY.md), [validation](docs/VALIDATION_RESULTS.md), and [development log](docs/DEVELOPMENT_LOG.md).

Setup and validation commands below cover the current implementation. Never commit credentials; `.env.example` contains no values. Default unit tests need no credentials; database integration uses dedicated local or ephemeral CI roles.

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

The build backend is also locked in the development group so `--no-build-isolation` uses the resolved environment. Coverage is reported in the terminal and `coverage.xml` (ignored). Coverage reports distinguish contract/ingestion runtime code from administrative setup. Tests require no credentials. Update dependency versions deliberately and commit the lockfile; CI uses `--locked` to reject drift.

The architecture import guard checks static imports, including relative imports, across contracts, ingestion, storage and intelligence. It is not a security sandbox and cannot prove dynamic import or runtime data isolation.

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

GitHub Actions is configured for push, pull request and manual runs with Python, frontend, and workflow/secret-check jobs. Actions are pinned to verified upstream commit IDs; validation-tool downloads use pinned SHA-256 checksums. The workflow uses read-only repository permissions and requires no provider keys. CI configuration is not evidence of a successful hosted run. The repository is published on GitHub; foundation CI passed at 265cf0d and Sprint 02 CI passed at b45aa7a ([run](https://github.com/mcariello1/fleet-intelligence-platform/actions/runs/47263734283)). Required checks and a deliberately failing PR remain phase-13 gates.

Additional local checks (tools installed separately):

```sh
actionlint -shellcheck="" -pyflakes=""
gitleaks git --redact --no-banner .
```

Tool versions and macOS download checksums are in `config/validation-tools.json`; Linux CI download checksums are in the workflow. actionlint validates workflow structure/expressions; optional shellcheck/pyflakes integrations are disabled consistently locally and in CI. Gitleaks reports are redacted. No secrets were added to configuration files.

Official tooling references: [uv GitHub Actions](https://docs.astral.sh/uv/guides/integration/github/), [Vite setup](https://vite.dev/guide/), [actionlint](https://github.com/rhysd/actionlint), [Gitleaks](https://github.com/gitleaks/gitleaks).

## Sprint 02 database setup and ingestion

Use a **new dedicated PostgreSQL 18.6 instance**. The bootstrap refuses existing role names; it does not alter an unrelated database. Native PostgreSQL was validated locally. Optional `compose.yaml` provides PostgreSQL only; Docker was unavailable locally, so Compose itself has not been executed here.

For native PostgreSQL (binaries on PATH):

```sh
mkdir -p .cache/postgres/socket
initdb -D .cache/postgres/data --auth-local=trust --auth-host=scram-sha-256 -U fleet_admin
pg_ctl -D .cache/postgres/data -l .cache/postgres/server.log \
  -o "-k $PWD/.cache/postgres/socket -h 127.0.0.1 -p 55432" start
export FLEET_ADMIN_DSN="host=$PWD/.cache/postgres/socket port=55432 user=fleet_admin dbname=postgres"
uv run --locked python scripts/provision_db.py --runtime-host 127.0.0.1
unset FLEET_ADMIN_DSN
```

The Unix socket is an administrative local-development entry point; application tests use TCP/SCRAM and three independently generated passwords. Provisioning creates `fleet_telemetry` and `fleet_truth`, applies checksummed migrations and writes `.cache/database-access.json` with mode 0600. Keep that file out of application/inference deployments. The scorer store is empty; no ground-truth data is generated.

For Compose instead, generate `.cache/database-admin-password` with a cryptographic random generator and mode 0600, run `docker compose up -d --wait`, supply the corresponding admin DSN externally, then run the same provisioning script. Do not run both native and Compose instances on port 55432. Bootstrap is deliberately one-time; on failure inspect the dedicated instance before explicitly recreating it. Future migration runs use `fleet_intelligence.storage.migrate.migrate` with administrative credentials.

Run all tests and local validation:

```sh
export FLEET_TEST_ACCESS_FILE="$PWD/.cache/database-access.json"
bash scripts/validate.sh --integration
```

Without `--integration`, database tests are explicitly skipped; this is not the full Sprint 02 acceptance check. CI always provisions an ephemeral PostgreSQL service and requires integration tests. No external provider/API credentials are used.

Run ingestion with the ingest DSN supplied as `FLEET_INGEST_DSN` by your local secret configuration:

```sh
uv run --locked python -m fleet_intelligence.backend.ingest_cli tests/fixtures/events.jsonl \
  --source-id 10000000-0000-4000-8000-000000000001 \
  --stream-id 20000000-0000-4000-8000-000000000001
```

To use the generated private local access file without printing credentials, this operator-only Python invocation passes only the ingest credential to the child:

```sh
uv run --locked python - <<'PY'
import json, os, subprocess, sys
from pathlib import Path
access = json.loads(Path('.cache/database-access.json').read_text())
env = {'PATH': os.environ.get('PATH', ''), 'FLEET_INGEST_DSN': access['ingest']}
subprocess.run([sys.executable, '-m', 'fleet_intelligence.backend.ingest_cli',
    'tests/fixtures/events.jsonl', '--source-id', '10000000-0000-4000-8000-000000000001',
    '--stream-id', '20000000-0000-4000-8000-000000000001'], env=env, check=True)
PY
```

Reuse source/stream IDs to resume. Use the same source with a new stream UUID for historical replay: normalized events remain deduplicated. Changing a file under an existing checkpoint fails explicitly. Exit codes: 0 complete, 1 unavailable/failed or completed with rejected/conflicting records, 2 invalid source/configuration. Quarantine is accessible only with ingestion/operator privileges. Raw input is retained without automatic deletion; this POC is bounded by operator-managed disk capacity. No production retention policy is claimed.

Event/mission schemas are in `config/schemas/`; `python scripts/export_schemas.py --check` detects drift. Fields and unit conversions are defined in `contracts/events.py` and `ingestion/normalization.py`. Optional configuration/location/exposure values remain unknown when absent. Exposure snapshots are not additive mission totals. Signal support is deliberately limited to speed, network latency, localization error and camera quality; expanding it requires a versioned contract review. The adapter does not invent fleet identifiers for unrelated public data.

Measure ingestion with `uv run --locked python scripts/benchmark_ingestion.py --events 100000`, using the ingest DSN environment above. It verifies accepted counts and a duplicate-only replay, then saves hardware, dataset hash, wall time, throughput and batch latency to `artifacts/ingestion-benchmark.json`. Fixture replication and database setup are excluded; fingerprinting, validation and durable writes are included. No full-pipeline NFR-06 claim follows from this measurement.

The two live LLM investigation providers remain required in future phases. No LLM calls, detection, clustering, fault injection or frontend features are included here.
