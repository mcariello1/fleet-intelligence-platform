# Fleet Failure Intelligence Platform

**Product & engineering requirements | v1.0 | 2026-12-02**  
**Status:** Proposed baseline — independent interview proof of concept, not approved company requirements.

## 1. Problem statement

Autonomous fleet teams collect disengagement and failure data across cities. Weekly reporting describes what happened, but the proposed opportunity is to explain why failures recur, group related incidents, and help engineering teams prioritize investigations. This understanding comes from the preliminary interview discussion; actual telemetry schemas, workflows and operating constraints remain unverified.

## 2. Objective and scope

Build a reproducible, end-to-end demonstration that transforms synthetic fleet telemetry into actionable failure investigations. The central question is: **Why are these systems failing, and which failures share a likely cause?**

Primary users: fleet operations, software and reliability engineers, and product managers. The system supports human investigation; it does not control robots, certify safety, or establish causation from correlation alone.

P0 = required for demo; P1 = stretch. Production integrations, live fleet access, automated remediation, production security certification and real-world accuracy claims are out of scope.

## 3. Functional requirements

| ID | Priority | Requirement | Acceptance criterion |
|---|---|---|---|
| FR-01 | P0 | Generate seeded synthetic telemetry across robots, cities, missions and software versions. | Same seed and configuration reproduce the same dataset; include healthy missions. |
| FR-02 | P0 | Inject controlled faults: localization drift, sensor degradation, network latency, and software regression. | Each scenario produces measurable symptoms; ground-truth labels are stored separately from inference inputs. |
| FR-03 | P0 | Ingest and normalize events into a persistent store. | Validate schema, timestamps and units; reject malformed records; repeated ingestion does not duplicate events. |
| FR-04 | P0 | Identify disengagement episodes and assemble surrounding telemetry. | Each incident links to robot, mission, city, version, time window and relevant events. |
| FR-05 | P0 | Extract diagnostic features and cluster related incidents. | Similar injected faults can be grouped across robots and cities; unrelated faults and unknowns are distinguishable. |
| FR-06 | P0 | Rank likely causes and expose supporting evidence. | Each hypothesis includes observed signals, confidence or evidence strength, and competing explanations; insufficient evidence yields unknown. |
| FR-07 | P0 | Display weekly fleet failure trends and cluster summaries. | Filter by city, time, version and failure group; show counts and rates with explicit exposure denominators. |
| FR-08 | P0 | Provide incident and cluster drill-down. | User can inspect timeline, contributing signals, affected robots and software versions, and proposed investigation steps. |
| FR-09 | P0 | Evaluate against held-out synthetic ground truth. | Report clustering and cause classification metrics, false positives, unknown cases and limitations without label leakage. |
| FR-10 | P0 | Automate build and test execution in GitHub Actions. | Pull requests run lint, unit, integration and deterministic evaluation tests; failed checks block the demonstrated release workflow. |
| FR-11 | P1 | Generate a weekly investigation summary. | Summary links claims to underlying metrics and incidents; no unsupported causal assertions. |
| FR-12 | P1 | Detect emerging regressions by software version. | Compare exposure-normalized rates and surface changes with sample sizes and uncertainty. |

## 4. Data and intelligence design

Minimum event fields: event_id, timestamp_utc, robot_id, mission_id, city, software_version, event_type, signal_name, signal_value, unit and disengagement indicator. Mission records include duration and distance when available. Ground truth contains scenario_id, fault family and injection window in a separate evaluation dataset.

Pipeline: simulator → ingestion/validation → event store → incident windows → feature extraction → clustering → cause hypotheses → API/dashboard. Start with interpretable rules and a simple clustering baseline; compare against a more advanced method only if justified. An LLM is optional for evidence-grounded summaries, not required for core detection.

Example: network latency increases before disengagements across several robots. The engine groups incidents by similar timing and signal behavior, identifies network degradation as a hypothesis, and exposes evidence. It must distinguish this from a software regression with similar symptoms where possible, or mark the cause uncertain.

## 5. Nonfunctional requirements

- NFR-01 Reproducibility: documented local setup, fixed seeds, pinned dependencies and repeatable evaluation command.
- NFR-02 Traceability: dashboard metrics and hypotheses link back to incident IDs and source telemetry.
- NFR-03 Data integrity: schema checks, deduplication, missing-value handling and explicit UTC timestamps.
- NFR-04 Privacy: synthetic data only; no company telemetry, credentials or confidential details in the repository.
- NFR-05 Maintainability: modular components, typed interfaces, documented decisions and automated tests.
- NFR-06 Performance: benchmark on a documented machine; provisional target of 100,000 events processed in under 60 seconds, excluding setup.

## 6. Validation and success criteria

Provisional targets, not measured results:

| Metric | Target |
|---|---|
| Synthetic dataset | 100 robots, 3 cities, 100,000 events, at least 4 fault families |
| Clustering | Adjusted Rand Index ≥ 0.80 on held-out labeled incidents; report noise coverage |
| Cause classification | Macro F1 ≥ 0.80 on held-out known fault families; report unknown and healthy false positives separately |
| Healthy mission false alerts | ≤ 5% on held-out healthy missions |
| Pipeline | Under 60 seconds for target dataset on documented hardware |
| CI | All required checks pass; report actual runtime and test coverage |

Use separate development and evaluation seeds; include overlapping symptoms, mixed faults, missing data, unseen scenarios and healthy controls. Compare against a simple baseline. Report misses and failure cases; do not tune on the final evaluation set. Synthetic performance does not establish real-world performance.

## 7. Proposed implementation plan

| Phase | Estimated active hours | Actual hours |
|---|---:|---:|
| Requirements and problem definition | 1 | — |
| Architecture and data model | 1.5 | — |
| Synthetic data generator | 2 | — |
| Fault injection | 2 | — |
| Ingestion and persistence | 2 | — |
| Intelligence engine | 4 | — |
| Dashboard | 3 | — |
| Automated tests and evaluation | 2 | — |
| CI/CD | 1.5 | — |
| Documentation and demo | 1 | — |
| **Total** | **20** | **Not logged** |

Proposed stack: Python, FastAPI, PostgreSQL, scikit-learn, React/Vite, pytest, Docker Compose and GitHub Actions. Simplify if needed to meet the timebox; deployment to a production environment is not required.

## 8. Engineering process and time tracking

Maintain `docs/DEVELOPMENT_LOG.md` from the first work session. For each session record date, start/end, breaks, active minutes, requirement IDs, objective, implementation, decisions, blockers, verification, AI assistance and commit hash. Distinguish elapsed calendar time from active engineering time; do not reconstruct unrecorded time as fact. Record planning and documentation time as well as coding. Track estimates versus actuals and explain meaningful deviations.

Maintain `docs/DECISIONS.md`, `docs/ARCHITECTURE.md`, `docs/VALIDATION_RESULTS.md` and a requirements-to-test mapping. Commit in small, meaningful increments. Record scope changes with rationale and date; preserve this baseline in Git. Disclose AI-generated contributions and the human review and validation performed.

## 9. Definition of done and interview demonstration

- P0 requirements implemented or explicitly documented as unmet with reasons.
- Reproducible local setup, synthetic dataset, passing CI and evaluation report available.
- Demonstrate a healthy baseline, inject a fault, ingest events, discover a cluster, inspect evidence and compare against hidden ground truth.
- Show weekly city/version trends, unknown cases and one meaningful limitation.
- Present actual active development hours, commit history, architectural tradeoffs, test results and proposed production next steps.

## 10. Open questions for discovery

What constitutes a disengagement versus a failure? Which telemetry signals, logs, timestamps and mission exposure measures are available? What existing triage tools and labels exist? How are incidents assigned to engineering teams? What latency, data volume, privacy and retention constraints apply? Which failure families are most costly? What evidence is required to close an investigation?

## 11. Revision history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-02 | Initial proposed requirements baseline; estimates and acceptance targets pending review. |
