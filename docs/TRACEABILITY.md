# Requirements traceability

Every inherited and amended requirement has a local backlog issue and planned validation. Foundation evidence does not complete domain requirements.

| Requirement | Issue | Planned validation | Status |
|---|---|---|---|
| FR-01 | FFI-003 | Seed/config canonical hash, healthy missions | Planned |
| FR-02 | FFI-004 | Paired fault symptoms and label leakage | Planned |
| FR-03 | FFI-005 | Malformed/duplicate/out-of-order transactional ingestion | Implemented and validated in Sprint 02 for synthetic ingestion; generator integration later |
| FR-04 | FFI-006 | Incident boundary and source linkage fixtures | Planned |
| FR-05 | FFI-007 | Feature fixtures, held-out ARI and noise coverage | Planned |
| FR-06 | FFI-008 | Evidence ranking, alternatives and unknown cases | Planned |
| FR-07 | FFI-012 | Filter/rate denominator API and UI checks | Planned |
| FR-08 | FFI-012 | Timeline and evidence drill-down browser checks | Planned |
| FR-09 | FFI-011 | Hand-scored and frozen held-out metrics | Planned |
| FR-10 | FFI-013 | CI failure gate, unit/integration/evaluation jobs | Hosted foundation and ingestion CI pass; full evaluation/release/branch-protection gate deferred |
| FR-11 | FFI-015 | Narrative evidence audit (P1) | Planned |
| FR-12 | FFI-015 | Exposure/uncertainty regression fixtures (P1) | Planned |
| NFR-01 | FFI-001 | Locked clean install, wheel import; seeded runs later | Locked setup, replay and benchmark reproducibility implemented; seeded evaluation later |
| NFR-02 | FFI-008 | Metric-to-source evidence links | Raw-to-normalized provenance implemented; downstream evidence links planned |
| NFR-03 | FFI-002 | UTC, unit, ID and missingness contracts | Implemented: strict v1 contracts, UTC/units/missingness, deduplication and SQL persistence |
| NFR-04 | FFI-001 | Secret handling; later payload/data audit | Secret scans and database/runtime credential isolation pass; future payload audits remain |
| NFR-05 | FFI-001 | Lint/types/tests/build and architecture import boundary | Typed ingestion boundaries, decisions and automated tests implemented |
| NFR-06 | FFI-014 | Documented hardware, deterministic 100k-event timing | 100k ingestion-only benchmark recorded; full deterministic pipeline target unmeasured |
| LLM-001 | FFI-009 | Mock plus two live adapter contracts | Planned |
| LLM-002 | FFI-009 | Invalid reports/evidence and abstention fixtures | Planned |
| LLM-003 | FFI-009 | Timeout, retry, injection and budget tests | Planned |
| EVAL-001 | FFI-011 | ≥100 healthy cases, seed/hash and truth access isolation | Storage/credential isolation gate passes; held-out dataset and future inference leakage gates planned |
| EVAL-002 | FFI-010 | Two live providers, matched input hashes | Planned |
| EVAL-003 | FFI-010 | Run persistence/resume and failure denominators | Planned |
| EVAL-004 | FFI-011 | Hand-scored metrics and entailment audit | Planned |
| EVAL-005 | FFI-013 | Frozen benchmark, failed-PR gate and actual CI evidence | Hosted ingestion checks pass; final benchmark, release gates and live comparisons deferred |
| EVAL-006 | FFI-012 | Comparison UI success/empty/error checks | Planned |
| EVAL-007 | FFI-010 | Credential-free mocks and separately budgeted live runs | Default tests require no provider keys/network; live LLM runner remains planned |

Sprint 01 increment 02 evidence: `tests/test_package.py` (7 cases), `tests/test_boundaries.py` (7 cases), `scripts/check_requirements.py`, `scripts/check_boundaries.py`, `scripts/smoke_wheel.py`; locked sync, Ruff, mypy and build passed locally. NFR-04 uses ignore rules; comprehensive secret audit remains in increment 04.

Sprint 01 increment 03 evidence (NFR-01/05, preparation only for FR-07/08): `frontend/src/App.test.tsx` has two passing rendered-component checks; locked offline npm ci, strict TypeScript and Vite production build passed. No dashboard functionality implemented.

Sprint 01 increment 04 evidence: `.github/workflows/ci.yml`, `scripts/validate.sh`, actionlint, Gitleaks history/candidate scans, clean local clone with candidate overlay and intentional failure probe. These support FR-10 and NFR-01/04/05 only at foundation level. EVAL-005/007 remain planned; no provider validation occurred.

## Sprint 02 milestone 01 — contracts

FFI-002 / NFR-03: `contracts/events.py`, `ingestion/normalization.py`, exported event/mission schemas and `tests/test_contracts.py` implement strict identities, UTC, units, missingness and optional metadata/exposure. FR-01/02/04 receive contracts only, not implementation. FR-03 persistence and EVAL-001 access isolation remain pending milestone 02. Existing hosted foundation CI is now verified at 265cf0d (see validation record); earlier no-remote statements are historical.

## Sprint 02 milestone 02 — persistence and isolation

FR-03 / FFI-005: PostgreSQL raw capture, normalized persistence, transactional outcomes/checkpoints, replay, conflicts and concurrent duplicates implemented; source orchestration/retry integration follows. NFR-02/03: batch checksum, raw ordinal foreign key, normalized hash and separate timestamps tested. EVAL-001 storage gate: real TCP/password negative CONNECT tests deny truth access to ingest/intelligence; restricted reads, role escalation and writes denied to intelligence. Full held-out/payload isolation remains later-phase work. NFR-04/05: least-privilege roles, checksummed SQL migrations and secret-free fixtures.

## Sprint 02 milestone 03 — source orchestration and operations

FR-03: synthetic JSONL source, bounded batches, fingerprinted cursors, resumable CLI and independent replay streams implemented. NFR-01/02/03/04/05: deterministic replay, sanitized logs, explicit outcomes, generated private configuration and optional local PostgreSQL Compose service. EVAL-001: inference environment allowlist tested in a real child process; no truth credentials inherited. EVAL-007: default unit/contract validation uses no database/provider credentials or network; integration explicitly uses ephemeral local database roles. Actual live LLM requirements remain unchanged and deferred.

## Sprint 02 milestone 04 — acceptance validation

FR-03 and NFR-03: implemented for synthetic telemetry, with 95 passing Python cases including 22 PostgreSQL integration cases. FFI-002/005 scope is implemented; generator integration remains a later requirement. NFR-02 source lineage is implemented, downstream metric/hypothesis linkage is deferred. NFR-01/04/05 extended with schema drift guards, explicit runtime dependencies in isolated wheel validation, strengthened static boundaries, source secret scans and reproducible setup. EVAL-001 storage/credential gate passes; no claim of complete held-out inference/prompt isolation before those components exist. FR-10 adds required-in-workflow PostgreSQL tests and a measured 10k-fixture CI smoke benchmark; branch-protection enforcement remains phase 13. NFR-06 remains deferred: ingestion-only measurement is not end-to-end acceptance.

Requirements still deferred: simulation FR-01, injection FR-02, incidents FR-04, analysis FR-05/06, dashboard FR-07/08, evaluation FR-09, all LLM requirements and EVAL-002–006 completion, FR-11/12 stretch. Two distinct live LLM providers remain mandatory for final POC acceptance. No live external telemetry requirement was introduced.
