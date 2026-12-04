# Sprint 02 completion report

## Executive summary

The approved phase 02/05 consolidation is implemented on `feature/sprint-02-telemetry-ingestion`. Synthetic JSONL telemetry now flows through strict versioned contracts, raw capture, normalization and transactional PostgreSQL persistence with traceable outcomes and resumable checkpoints. Runtime roles enforce the mandatory ground-truth storage isolation gate. No merge to main, external telemetry integration, simulation, detection, LLM integration or frontend feature work occurred.

## Requirements delivered and deferred

- FR-03 and NFR-03: strict contracts, UTC/unit normalization, explicit missingness, persistent ingestion, duplicates/conflicts and recovery implemented.
- NFR-01/02/04/05: reproducible setup/replay, raw lineage, secure role-specific configuration, typed boundaries and automated validation extended. Downstream metric/hypothesis lineage remains future work.
- EVAL-001: actual database/credential isolation implemented and tested. Held-out datasets, future prompts/payloads and full intelligence-process deployment isolation remain consuming-phase gates.
- FR-10 and EVAL-005/007: deterministic ingestion CI runs with synthetic fixtures and ephemeral database credentials; no external API credentials. Full evaluation, branch protection and final release acceptance remain deferred.
- NFR-06: ingestion component measured; no claim of full deterministic pipeline acceptance.
- FR-01/02/04–09, LLM-001–003 and EVAL-002–006 domain implementations remain deferred. Two live LLM investigation providers are still mandatory in phases 09–10. FR-11/12 remain stretch.

Optional observable fields accommodate stable robot/mission/correlation identities, software/firmware/hardware configuration, geographic/operational context and autonomous duration/distance. Unknown values remain null or explicitly unknown; no synthetic metadata is invented by ingestion. Exposure snapshots are not automatically summed. No material requirements expansion was needed.

## Architecture and data flow

```text
Versioned source → exact restricted raw bytes → versioned decoder → neutral Event v1
               → one transaction: normalized events + outcomes + checkpoint
               → future read-only intelligence role

Invalid/conflicting records → restricted quarantine
Separate truth database → scorer role only
```

A source port separates retrieval from a decoder port that maps raw bytes. The default adapter is synthetic JSONL; a test-only alternative proves format independence. File hashes and byte cursors support deterministic resume/replay. UUID source/event identity and SQL uniqueness prevent duplication; a second conflicting payload is preserved and classified without replacing the original. Stream/source advisory locks prevent ownership and replay races. Recovery requires the original normalization version.

Batches are limited to 1,000 records, 64 KiB per record and 16 MiB total. Retries are bounded, use explicit error categories and never substitute synthetic success for unavailable data. Logs contain opaque IDs, statuses, counts and timing, never raw payloads or exception text. No ORM, broker or distributed worker was introduced.

## Validation and meaningful coverage

Local full acceptance: 95 Python tests, including 22 real PostgreSQL integration cases, zero skips; 2 unchanged frontend tests. Ruff, strict mypy, contract-schema drift, requirements preservation, architecture boundaries, locked environment, source/wheel build, isolated installed-wheel imports/resources, TypeScript/Vite, workflow lint and secret scans pass.

Coverage: 486/523 executable lines (92.93%) and 123/146 branches (84.25%); combined report 91%. PostgreSQL persistence 98% combined, orchestration 97%, JSONL source 95%, event contracts 94%, normalization/decoder/config/batch contracts 100%. Administrative bootstrap runs before pytest and is not presented as fully covered; its 27% reported coverage is included in the overall denominator. These are domain checks, not the Sprint 01 single-statement scaffold figure.

Hosted acceptance: [run 47263734283](https://github.com/mcariello1/fleet-intelligence-platform/actions/runs/47263734283), commit b45aa7a, all three jobs successful. Downloaded JUnit: 95 tests, zero failures/errors/skips, 1.774s; coverage matches local. Earlier run 47263133592 failed at a fresh-runner offline packaging assumption; the subsequent packaging correction passed. No branch-protection claim is made.

## Ground-truth isolation evidence

| Gate | Actual test result |
|---|---|
| Ingestion credentials connect to truth database | Denied by PostgreSQL |
| Intelligence credentials connect to truth database | Denied by PostgreSQL |
| Intelligence reads raw batches/outcomes/quarantine/checkpoints/migrations | Each denied by PostgreSQL |
| Intelligence reads normalized telemetry | Allowed |
| Intelligence writes/deletes telemetry, creates schema or assumes privileged roles | Denied |
| Ingestion assumes scorer role or rewrites raw payload | Denied |
| Scorer reads truth store | Allowed; store contains no generated truth |
| Scorer connects to telemetry | Denied |
| Incorrect runtime password | Authentication failed over TCP/SCRAM |
| Inference child-process environment contains parent truth/admin/test credentials | Absent under tested environment allowlist |
| Adversarial extra truth field | Rejected, quarantined outside reader access |

Ordinary fixtures use neutral filenames and UUID identities; no injected defect labels exist. Static import tests supplement these actual permission checks. Database/OS administrators remain trusted, and the future inference process must not receive administrative access files or truth mounts. Schema validation alone cannot prove that arbitrary future human-authored text contains no covert labels; future generator/prompt audits remain mandatory.

## Ingestion measurements

| Measurement | Local committed runtime | Hosted smoke |
|---|---:|---:|
| Events | 100,000 | 10,000 |
| Elapsed ingestion | 56.370523s | 5.338252s |
| Throughput | 1,773.98 events/s | 1,873.27 events/s |
| Batch p50 / p95 | 0.532948s / 0.840087s | 0.526514s / 0.557169s |
| Replay duplicates / added events | 100,000 / 0 | 10,000 / 0 |
| Replay elapsed | 53.912109s | 5.187111s |

Local: clean runtime commit 7983307, Apple M5, 10 logical CPUs, 16 GiB, macOS 26.6 arm64, Python 3.12.16, PostgreSQL 18.6. Hosted: b45aa7a, 4 logical CPUs, ~16 GB Linux x86_64 runner, PostgreSQL 18.6. The packaging correction does not change ingestion runtime.

Exact dataset hashes, hardware and limitations are in `docs/benchmarks/sprint-02-local.json` and `docs/benchmarks/sprint-02-hosted.json`. Measurements include fingerprinting, validation and durable writes; exclude fixture replication and environment/database setup. The local database retained earlier test/benchmark rows. Shared-machine load and warm caches were not controlled; one final run is not a statistical performance study. The preliminary dirty-worktree result is documented separately. Full NFR-06 pipeline performance is unmeasured, and this ingestion result leaves limited headroom for later components.

## Reviewable commits

1. `1e8920b` — versioned observable telemetry contracts.
2. `5a581fc` — transactional persistence, recovery and database isolation.
3. `f16b309` — bounded source ingestion, CLI and operational reporting.
4. `7983307` — CI, contract/security/concurrency review and packaging gates.
5. `b45aa7a` — fresh-runner locked-dependency correction and benchmark evidence.
6. This report's documentation commit — successful hosted evidence and final traceability.

## Limitations and next work

The initial signal registry deliberately supports four observable signal types. Additional sources/signals require reviewed adapter/schema evolution. Raw retention is operator-managed; no production retention service is implemented. Native PostgreSQL and CI PostgreSQL are validated; optional Compose was not executed locally because Docker was unavailable. Bootstrap targets a new dedicated cluster and refuses existing role names. No full-fleet simulation, fault injection, analysis or live LLM acceptance exists yet. Human code review remains pending. Agent/tool wall time included approvals and a server interruption; human active hours were not measured.

## Files created and modified

Inventory relative to the Sprint 01 baseline follows; no frontend source files changed.

| Change | Path |
|---|---|
| Modified | `.env.example` |
| Modified | `.github/workflows/ci.yml` |
| Modified | `README.md` |
| Created | `compose.yaml` |
| Created | `config/schemas/event-v1.json` |
| Created | `config/schemas/mission-v1.json` |
| Modified | `docs/ARCHITECTURE.md` |
| Modified | `docs/DECISIONS.md` |
| Modified | `docs/DEVELOPMENT_LOG.md` |
| Modified | `docs/ROADMAP.md` |
| Modified | `docs/TRACEABILITY.md` |
| Modified | `docs/VALIDATION_RESULTS.md` |
| Created | `docs/benchmarks/sprint-02-local.json` |
| Modified | `pyproject.toml` |
| Created | `scripts/benchmark_ingestion.py` |
| Modified | `scripts/check_boundaries.py` |
| Created | `scripts/export_schemas.py` |
| Created | `scripts/provision_db.py` |
| Modified | `scripts/smoke_wheel.py` |
| Modified | `scripts/validate.sh` |
| Created | `src/fleet_intelligence/backend/ingest_cli.py` |
| Created | `src/fleet_intelligence/contracts/__init__.py` |
| Created | `src/fleet_intelligence/contracts/events.py` |
| Created | `src/fleet_intelligence/contracts/ingestion.py` |
| Created | `src/fleet_intelligence/ingestion/__init__.py` |
| Created | `src/fleet_intelligence/ingestion/config.py` |
| Created | `src/fleet_intelligence/ingestion/decoders.py` |
| Created | `src/fleet_intelligence/ingestion/normalization.py` |
| Created | `src/fleet_intelligence/ingestion/service.py` |
| Created | `src/fleet_intelligence/ingestion/sources.py` |
| Created | `src/fleet_intelligence/storage/__init__.py` |
| Created | `src/fleet_intelligence/storage/interfaces.py` |
| Created | `src/fleet_intelligence/storage/migrate.py` |
| Created | `src/fleet_intelligence/storage/migrations/001_telemetry.sql` |
| Created | `src/fleet_intelligence/storage/migrations/001_truth.sql` |
| Created | `src/fleet_intelligence/storage/postgres.py` |
| Created | `src/fleet_intelligence/storage/provision.py` |
| Created | `tests/conftest.py` |
| Created | `tests/fixtures/events.jsonl` |
| Created | `tests/integration/test_storage.py` |
| Modified | `tests/test_boundaries.py` |
| Created | `tests/test_contracts.py` |
| Created | `tests/test_ingestion.py` |
| Modified | `uv.lock` |
| Created | `docs/SPRINT_02_REPORT.md` |
| Created | `docs/benchmarks/sprint-02-hosted.json` |
