# Development log

Session date: 2026-12-02 America/Los_Angeles (UTC timestamps below may fall on December 3).

Initial repository inspection and prior planning: **untracked**. No reconstructed durations. Recorded intervals measure agent wall-clock implementation and validation separately, including tool waits; they are not measured human active engineering hours. No breaks are deducted unless recorded. AI authored the foundation and executed validation. Human approved scope; subsequent code review is pending.

Commit references: each increment's commit contains its log entry; use `git log --oneline` to resolve that descriptive commit. A later entry records preceding hashes, avoiding self-referential commit hashes.

## Increment 01 — Requirements and foundation plan

Implementation: 2026-12-03T00:43:05.826803+00:00 → 2026-12-03T00:44:52.399282+00:00 (106.572 seconds).
Validation: 2026-12-03T00:44:52.399282+00:00 → 2026-12-03T00:44:52.480060+00:00 (0.081 seconds).
Breaks: none recorded. Post-validation logging/commit overhead: untracked.

Requirements: NFR-01/04/05; all IDs mapped to local issues. Created v1.1, architecture decisions, roadmap, traceability and secret exclusions. Validation: check_requirements.py passed (baseline SHA-256 unchanged, 28 mapped requirements, 10 amendments); git diff --check passed. No validation failures. No business features implemented. Commit subject: docs: establish approved requirements and sprint foundation.

Previous increment commit: `4eecd50`. Git index writes initially denied by sandbox; approved retry succeeded. This permission/commit overhead is untracked.

## Increment 02 — Locked Python environment and package scaffolding

Implementation: 2026-12-03T00:45:07.678047+00:00 → 2026-12-03T00:47:14.968858+00:00 (127.291 seconds).
Validation: 2026-12-03T00:47:14.968858+00:00 → 2026-12-03T00:48:08.511253+00:00 (53.542 seconds).
Breaks: none recorded. Post-validation logging/commit overhead: untracked.

Requirements: NFR-01/04/05. Installed repository-local uv 0.13.12 and Python 3.12.16; added locked tooling, typed src namespaces, smoke and import-boundary tests. Validation interval includes validation-harness authoring and archive inspection. Results: 14 pytest tests passed, Ruff/mypy passed, locked offline sync and build passed, isolated wheel smoke passed. Coverage 100% of one executable package statement. Setup DNS failures remediated by approved network access; yanked Hatchling replaced; Ruff preparation findings fixed. Detailed commands and results: README.md and VALIDATION_RESULTS.md. Commit subject: build: establish locked Python 3.12 package foundation.

Previous increment commit: `ef2981c`.

## Increment 03 — React TypeScript Vite foundation

Implementation: 2026-12-03T00:48:45.301972+00:00 → 2026-12-03T00:49:21.509831+00:00 (36.208 seconds).
Validation: 2026-12-03T00:49:21.509831+00:00 → 2026-12-03T00:49:40.152893+00:00 (18.643 seconds).
Breaks: none recorded. Post-validation logging/commit overhead: untracked.

Requirements: NFR-01/05; preparation for FR-07/08 only. Added minimal page, strict TypeScript, Vitest/jsdom component smoke tests, exact npm dependencies and lockfile, pinned Node/npm and setup instructions. Validation: clean offline npm ci, two component tests, TypeScript and production build passed; 14 Python regression tests and requirements check passed. Initial npm DNS failure resolved with approved network access; optional fsevents script warning remains informational. Commit subject: build: add minimal React TypeScript Vite foundation.

Previous increment commit: `ddd7107`. Measured wall-clock intervals include approval/network/tool waits and validation preparation; they must not be described as human active coding hours. Waiting and active subintervals were not separately measured.

## Increment 04 — CI configuration and clean setup validation

Implementation: 2026-12-03T00:53:58.038072+00:00 → 2026-12-03T01:10:52.974876+00:00 (1014.937 seconds).
Validation: 2026-12-03T01:10:52.974876+00:00 → 2026-12-03T01:12:20.541907+00:00 (87.567 seconds).
Breaks: none recorded. Post-validation logging/commit overhead: untracked.

Requirements: FR-10 foundation, NFR-01/04/05. Added pinned GitHub Actions Python/frontend/repository jobs, checksum-verified actionlint/Gitleaks, fail-fast local validation script, tooling metadata and setup documentation. Validation: full local and clean-clone candidate checks passed (14 Python, 2 frontend tests), lint/types/build/wheel checks passed, actionlint passed after six malformed action references were corrected, Gitleaks history and candidate source scans detected zero leaks. One intentional negative pytest probe failed as expected and was removed. HTTP 404 action lookup resolved through published releases. No remote exists, so remote CI/branch protection remain unverified. Commit subject: ci: configure validated foundation checks and secret scanning.

## Sprint 02 milestone 01 — observable contracts

Started 2026-12-03T04:17:02Z; agent wall-clock work includes tools/waits, not human active hours. Approved phase consolidation, Pydantic/SQL architecture and synthetic-source scope recorded in ADR-008/009. Implemented closed event/mission contracts, optional configuration/context/exposure, canonical hashing, unit normalization, JSON schemas and 24 contract cases. FR-03/NFR-03 foundation; FR-01/02/04 contracts only. Validation: 38 tests passed, strict types and lint/format passed; datetime parsing failure corrected before commit. AI authored code/tests/docs; human review pending. No breaks measured; exact human active duration unavailable. Previous commit: 265cf0d.

## Sprint 02 milestone 02 — PostgreSQL persistence and isolation

Following contract commit 1e8920b, implemented migrations, dedicated provisioning, durable raw capture and atomic processing. Added 15 real PostgreSQL integration cases; all 53 tests passed. Agent wall-clock includes approved PostgreSQL setup and socket waits; human active time is not measured. Requirements: FR-03, NFR-02/03/04/05, EVAL-001 storage gate. ADR-010 records transaction/replay/access choices. No simulated fault engine or analysis introduced. Local credentials generated into ignored mode-0600 file; no secret printed. AI implementation and validation; human review pending.

## Sprint 02 milestone 03 — replay source and operational interface

Following 5a581fc, implemented provider-neutral source protocol, immutable synthetic JSONL adapter, bounded retries/timeouts, explicit run status, JSON logging/counts/latency, CLI and role-specific configuration. Added 25 unit/integration cases; 78 total tests passed with PostgreSQL. Added optional Compose and ingestion-only benchmark command, with measurement reserved for milestone 04. FR-03/NFR-01–05 and EVAL-001/007 groundwork. ADR-011 records limits and operational boundaries. Agent wall-clock includes execution/approval waits; human active hours unavailable. AI authorship; human review pending.

## Sprint 02 milestone 04 — CI, review fixes and final local validation

Following f16b309, added real PostgreSQL CI, schema/packaging checks, benchmark artifacts and complete setup instructions. Reviewed adapter extensibility, stream concurrency and text validation; fixed these with regression tests. 95 Python tests plus 2 frontend tests pass; strict lint/types, archive/wheel validation and source secret scan pass. Requirements FR-03/NFR-01–05 plus EVAL-001/007 groundwork; full NFR-06 and downstream functionality deferred. ADR-012 records review decisions.

Execution was interrupted by a server restart after the initial benchmark; user requested continuation. Resumed validation completed at 2026-12-04T03:57:23Z (December 3 Pacific). The interruption and exact active subintervals were not measured and are not counted as human active time. Initial run measured 100,000 accepted events in 25.622s and replayed 100,000 duplicates in 24.794s on Apple M5/16 GiB; that preliminary run used a dirty worktree and is not the final benchmark evidence. AI authored and validated changes; human review pending. Publication/CI and final benchmark are next.

## Sprint 02 publication follow-up

Published feature branch at 7983307; main untouched. Final benchmark at clean 7983307 measured 56.370523s for 100k accepted events and 53.912109s for duplicate-only replay; full result committed under docs/benchmarks. Hosted run 47263133592 failed only at offline dependency installation in the wheel smoke step. Corrected the validation harness to require lockfile hashes and honor environment-controlled offline mode; local isolated-wheel check, lint and types passed. No application/runtime change. Prior restart downtime and approval waits remain unmeasured; no claim of human active hours.

## Sprint 02 completion evidence

Packaging correction b45aa7a passed hosted run 47263734283. Downloaded artifacts confirm 95 passing tests, zero skips, matching coverage and 10k ingestion/replay benchmark. Updated current traceability statuses, retained historical milestone evidence and prepared Sprint 02 completion report/file inventory. Five preceding implementation/validation commits remain reviewable; final documentation commit records their outcomes. Feature branch only; main unchanged. Human review and future-phase acceptance remain pending. No measured human active-hour total is available; do not equate the multi-day interrupted wall interval with the 18–26-hour planning estimate.
