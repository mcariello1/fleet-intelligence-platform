# Validation results

Sprint 01 results will be appended from actual command executions. Historical Sprint 01 records below predate publication. Hosted foundation CI subsequently passed; live providers, domain evaluation and full-pipeline performance remain pending.

## Increment 01

`python3 scripts/check_requirements.py`: PASS; baseline hash unchanged, 28 requirement mappings and 10 amendments. `git diff --check`: PASS.

## Increment 02

Python 3.12.16, uv 0.13.12. `uv sync --locked --offline`, Ruff check/format, strict mypy, pytest, requirements check, import-boundary check, `uv build --no-build-isolation --offline`, and isolated wheel smoke: PASS. Pytest: 14 passed in 0.05s, zero failures. Package coverage: 100% of one executable statement, no domain implementation. Wheel inspected: only package and distribution metadata included; source archive inspected: no local tools/cache/secrets.

Observed setup failures: sandbox DNS blocked pip/uv downloads; approved network reruns succeeded. Initial Hatchling 1.30.0 was yanked; replaced with 1.33.0. Initial Ruff preparation reported import ordering and a long line; automatic import fix and formatting resolved both. Build warned cache was inside source tree; archive inspection confirmed exclusion. No unresolved Python validation failure.

## Increment 03

Node 26.10.0, npm 11.19.1. `npm ci --prefix frontend --offline --cache "$PWD/.cache/npm"`: PASS. `npm test --prefix frontend`: 2 passed, zero failed (Vitest reported 370ms). `npm run build --prefix frontend`: TypeScript and Vite passed (Vite reported 296ms). Python regression: 14 passed in 0.04s; requirements check and diff whitespace check passed. npm install audit reported zero vulnerabilities at installation time; this is not a guarantee against undiscovered vulnerabilities.

Setup failure: sandbox npm DNS ENOTFOUND; approved network retry succeeded. npm warned about unapproved optional fsevents install script; no script approval was granted, and tests/build passed without it. Frontend coverage and real-browser E2E were not measured/run.

## Increment 04

- `bash scripts/validate.sh` with offline uv/npm caches: PASS locally and in a separate local Git clone with the uncommitted candidate files overlaid. The clone created a new `.venv` and new `node_modules`; it reused download caches, not installed environments. This is not a remote clone or hosted CI run.
- Clean candidate Python suite: 14 passed in 0.04s; Ruff check/format and strict mypy (12 source files) passed. Package coverage remains 100% of one executable statement.
- Clean candidate frontend: 2 passed (Vitest 385ms); TypeScript passed; Vite production build passed (292ms).
- Source/wheel build and isolated wheel installation/import passed.
- actionlint 1.7.12: initially FAILED with six invalid action references (repository names omitted); corrected to owner/repo@commit and rerun PASSED.
- Gitleaks 8.30.1: existing three-commit history and candidate source directory scans PASSED, zero detected leaks, output redacted. Ignore-rule checks passed for local credentials, private key paths, environments and node_modules; `.env.example` remains trackable.
- Local negative probe: an intentionally failing pytest test in the disposable checkout failed once in 0.01s and returned exit code 1 as expected; the probe file was removed. This does not demonstrate branch protection or a failed GitHub PR.
- Setup lookup failure: an assumed action major tag returned HTTP 404. Remediation: query published release tags, resolve commit IDs, and pin those IDs. Validation binaries were checked against published SHA-256 manifests. Linux binaries have not been executed locally.
- Remote GitHub Actions: NOT RUN (no remote). Required checks/branch protection: NOT CONFIGURED. Live provider tests: NOT RUN. Mock provider tests: NOT IMPLEMENTED; generic package smoke tests are not provider validation.

No unresolved local validation failure remains. No domain evaluation, telemetry performance measurement, frontend coverage or real-browser end-to-end test has run.

## Publication verification and Sprint 02 milestone 01

Foundation hosted runs at 265cf0d passed: https://github.com/mcariello1/fleet-intelligence-platform/actions/runs/47033311585 (main), https://github.com/mcariello1/fleet-intelligence-platform/actions/runs/47033478338 (feature branch). Branch protection is not demonstrated.

Contract milestone: 38 Python tests passed (24 new), strict mypy passed, Ruff lint/format passed. Statement/branch combined coverage 91% across 123 executable statements, no persistence claims yet. Initial strict datetime parsing tests exposed a validator/JSON-mode mismatch; explicit ISO parsing fixed it and all tests were rerun. Dependency download needed network approval; Pydantic 2.14.4 and psycopg/binary 3.3.9 are locked. No live provider credentials used.

## Sprint 02 milestone 02

PostgreSQL 18.6 dedicated local instance, separate generated role passwords with SCRAM TCP authentication. `pytest --integration`: 53 passed (15 new integration tests), including concurrent duplicate attempts, replay/conflict, rollback with durable raw retention, checkpoint recovery, lineage, migration repeat/drift and denied database/role/table operations. All expected permission denials occurred; wrong-password authentication also failed as expected. Combined statement/branch coverage: 80% overall including administrative bootstrap (run before pytest); transactional storage 97%. Ruff and strict mypy pass. Initial initdb/shared-memory and socket access were blocked by sandbox; approved executions succeeded. No existing database was altered.

## Sprint 02 milestone 03

`pytest --integration`: 78 passed, zero skips, including JSONL resume/replay, CLI ingestion, adversarial extra truth-field rejection, environment isolation, bounded transient-source retries, permanent authentication failure, byte/record limits and structured logging. Default suite: 60 passed, 18 database tests explicitly skipped. Combined branch/statement coverage 89% across 503 executable statements; ingestion config 100%, source adapter 95%, orchestration 92%, persistence 97%. Administrative provisioning runs outside coverage and is reported separately. Ruff, format and strict mypy pass. No live external provider called.

## Sprint 02 milestone 04 — local acceptance, 2026-12-03 Pacific

Full `scripts/validate.sh --integration --junitxml=artifacts/pytest.xml`: PASS. 95 Python tests (22 integration), zero skips, in 1.43 seconds; 2 unchanged frontend tests; locked sync, Ruff, strict mypy (34 files), schema drift, requirements, extended import boundaries, source/wheel build, isolated wheel imports and packaged migrations, TypeScript/Vite and diff checks passed. Coverage: 486/523 executable lines (92.93%), 123/146 branches (84.25%), combined 91%. Normalization/config/decoder/batch contracts 100% combined; orchestration 97%, PostgreSQL persistence 98%. Bootstrap runs before pytest and is not counted as covered; its 27% coverage reduces overall coverage honestly.

Additional review checks: actionlint passed; candidate tracked/unignored source scan found zero leaks; source archive contains 76 entries and no cache/environment/credential directories. Optional fsevents script warning remains nonblocking. Local packaging initially failed because an offline unconstrained resolver lacked dependency metadata; smoke validation now exports exact runtime dependencies from uv.lock, syncs them offline into a new environment and installs the wheel without re-resolving dependencies. This passed and now runs in CI.

Review fixes validated: concurrent different-source/same-stream ownership, alternate decoder/raw-byte preservation, required original normalization version during recovery, and control-character rejection without losing valid sibling records. No unresolved local test failure remains. Hosted Sprint 02 results and final clean-commit benchmark will be appended after publication.

## Sprint 02 clean-commit benchmark and hosted packaging correction

Clean runtime commit `79833070ae13e092d476a49344341efa81fd5b74`: 100,000 accepted events, 1,000-record batches, 56.370523 seconds, 1,773.98 events/second. Batch latency p50 0.532948s, p95 0.840087s. Historical replay: 100,000 duplicates, zero added events, 53.912109s. Apple M5, 10 logical CPUs, 16 GiB RAM, macOS 26.6 arm64, Python 3.12.16, PostgreSQL 18.6. Exact dataset hash and limitations: `docs/benchmarks/sprint-02-local.json`. This reused the dedicated test database containing earlier benchmark/test rows; it is one shared-laptop measurement, not a controlled cold-cache comparison. The preliminary dirty-worktree 25.62s run is not substituted for this final result. NFR-06 end-to-end remains unmeasured.

Hosted run https://github.com/mcariello1/fleet-intelligence-platform/actions/runs/47263133592 failed at isolated wheel setup after preceding test/benchmark steps succeeded: the fresh Linux cache lacked index metadata for offline pip sync. Correction: use hash-verified exact lockfile requirements and honor explicit `UV_OFFLINE=1` for cached local runs; permit registry access on fresh CI runners. Local isolated-wheel rerun with UV_OFFLINE=1, Ruff and mypy passed. Runtime ingestion code is unchanged by this packaging-only correction. A follow-up hosted run is required before declaring CI green.

## Sprint 02 hosted acceptance — PASS

Successful run at b45aa7a: https://github.com/mcariello1/fleet-intelligence-platform/actions/runs/47263734283 . All three jobs passed: Python contracts/PostgreSQL integration, frontend foundation, workflow/secret checks. Downloaded CI artifacts confirm 95 tests, zero failures/errors/skips, 1.774s. Coverage matches local: 486/523 lines and 123/146 branches. Fresh Linux provisioning and migrations succeeded; wheel setup passed after the packaging correction.

Hosted 10,000-event ingestion smoke: 5.338252s, 1,873.27 events/second; 10,000 duplicates on replay in 5.187111s. Four logical CPUs, ~16 GB runner memory, Ubuntu job / Linux x86_64, Python 3.12.16 and PostgreSQL 18.6. Exact artifact preserved in `docs/benchmarks/sprint-02-hosted.json`. This smaller hosted smoke run is not a 100k performance measurement. Initial failed hosted run remains documented above; it is not hidden or counted as passing. Branch protection and a failed PR release gate remain deferred.
