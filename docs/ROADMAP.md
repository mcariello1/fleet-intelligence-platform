# Roadmap and local backlog

Sprint 01 is execution-plan phase 01. Local issue IDs below serve as the issue backlog until a remote is configured. Later-phase entries are planned, not implemented.

| Issue | Phase | Scope | Requirements |
|---|---|---|---|
| FFI-001 | 01 | Requirements and foundation | NFR-01/04/05, FR-10 foundation |
| FFI-002 | 02 | Architecture, contracts, migrations and storage isolation | FR-01–04, NFR-03, EVAL-001 |
| FFI-003 | 03 | Deterministic generator | FR-01 |
| FFI-004 | 04 | Fault injection and leakage checks | FR-02, EVAL-001 |
| FFI-005 | 05 | Ingestion and persistence | FR-03 |
| FFI-006 | 06 | Incident windows and features | FR-04/05 |
| FFI-007 | 07 | Rules, clustering and exposure rates | FR-05/06/07 |
| FFI-008 | 08 | Read-only evidence tools | FR-06/08, NFR-02 |
| FFI-009 | 09 | Neutral adapter and first live provider | LLM-001–003 |
| FFI-010 | 10 | Second live provider and runner | EVAL-002/003/007 |
| FFI-011 | 11 | Scoring and matched benchmark | FR-09, EVAL-001/004/005 |
| FFI-012 | 12 | API/dashboard and comparison | FR-07/08, EVAL-006 |
| FFI-013 | 13 | Complete CI, services and release gate | FR-10, EVAL-005/007 |
| FFI-014 | 14 | Final benchmark and interview evidence | NFR-01–06 |
| FFI-015 | stretch | Weekly narrative and advanced regressions | FR-11/12 |

Sprint 02 implements the approved consolidated contracts/ingestion foundation below. Next domain work is phase 03 deterministic generation, followed by phase 04 injection, including integration with these contracts. Final POC acceptance remains blocked until both live providers have been evaluated.

## Approved Sprint 02 revision — 2026-12-02

FFI-002 and FFI-005 are consolidated into Sprint 02. Rationale: establish and test ingestion contracts/storage before building the simulator. Hand-authored synthetic fixtures satisfy ingestion development dependencies; end-to-end generator/injection integration stays with subsequent phases. FFI-003/004, FFI-006 onward remain unimplemented. No live telemetry providers are added; phases 09–10 retain two live LLM providers. Downstream executable schemas move to their consuming phases. Original phase estimates are superseded by the approved Sprint 02 estimate of 18–26 engineering hours plus contingency.
