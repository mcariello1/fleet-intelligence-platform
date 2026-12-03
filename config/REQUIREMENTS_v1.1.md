# Fleet Failure Intelligence Platform — requirements v1.1

Approved scope amendment, 2026-12-02. Independent proof of concept; not company requirements.

## Authority and preserved baseline

This amendment incorporates `config/REQUIREMENTS.md` v1.0 unchanged. All FR-01–12 and NFR-01–06 remain applicable except the explicit amendments below. User-approved v1.1 overrides conflicting statements in v1.0 and the proposed execution-plan PDF. The PDF remains a historical planning artifact.

## Amendments

- LLM investigation and comparison are P0. Two distinct live hosted providers are mandatory for final POC acceptance. Missing credentials or failed live validation block that acceptance; mocks cannot substitute.
- Deterministic rules and clustering remain independent of LLM providers. Exact models are configurable and selected in a later phase after access and cost checks.
- NFR-06 measures 100,000 events through ingestion, incident extraction, features, clustering and deterministic cause analysis in under 60 seconds on documented hardware. Exclude environment setup, data generation and external LLM latency; report component timings and LLM latency separately.
- FR-09 uses frozen development/evaluation seed separation, at least 100 held-out healthy mission cases, known single faults, mixed faults, unseen scenarios and missing-data cases. Suggested minimum suite: 70 known single faults across four core families, 10 mixed, 10 unseen and 100 healthy (190 total). Camera degradation is the initial sensor-degradation scenario. Battery faults remain optional and do not displace healthy controls.
- Healthy false-alert rate target remains ≤5%, with numerator and denominator reported. ARI ≥0.80 and macro F1 ≥0.80 apply to known single-fault cases; report noise and mixed cases separately. These are targets, not measured results.
- FR-11 weekly narrative and FR-12 advanced emerging-regression detection remain P1. Basic exposure-normalized city/version comparisons support FR-07.

## Additional P0 requirements

| ID | Requirement | Explicit acceptance criteria |
|---|---|---|
| LLM-001 | Provider-neutral investigation interface. | Identical typed request/report contracts support a mock and two distinct live hosted providers; model IDs are configuration; core analysis imports no vendor SDK. Contract tests exercise each adapter. |
| LLM-002 | Evidence-grounded structured investigation. | Reports contain cause codes, hypotheses, evidence IDs, alternatives, uncertainty and investigation actions. Validate schema and evidence references; reject nonexistent IDs; insufficient evidence produces abstention. Manually audit entailment separately from reference validity. |
| LLM-003 | Bounded, resilient execution. | Enforce configured tool, retry, token and cost limits; only read-only tools. Tests cover malformed output, timeouts, rate limits, prompt injection and budget exhaustion. Return explicit error/abstention, redact secrets and treat retrieved text as untrusted. |
| EVAL-001 | Isolated held-out truth. | Freeze distinct development/evaluation seeds and hashes; at least 100 healthy controls plus known, mixed, unseen and missing-data cases. Truth is scorer-only, never inference payloads, prompts, logs, label-bearing IDs or accessible stores. Payload and credential isolation tests pass. |
| EVAL-002 | Fair live-provider comparison. | Run both distinct live providers on the same frozen cases, canonical evidence, output schema, tool permissions and comparable budgets. Persist input hashes and disclose provider-specific differences. Mock and live results are separate. |
| EVAL-003 | Reproducible run records. | Every case records provider/model identifier, prompt/config versions, dataset/evidence hashes, timestamps, latency, tokens, actual cost or explicitly unavailable cost, and errors. Test persistence, resume, partial failure and budget enforcement; failed cases remain in denominators. |
| EVAL-004 | Verified scoring. | Hand-scored fixtures verify ARI, macro F1, mixed-fault multilabel metrics, unknown abstention and healthy false alerts. Report sample sizes, noise coverage, evidence validity and unsupported claims. Compare rules-only, LLM-only and hybrid with matched cases; audit entailment manually. |
| EVAL-005 | Honest release gates. | Deterministic lint, types, unit, integration and evaluation checks pass; report actual CI links/results. Freeze prompts before final held-out scoring; repeat a predefined subset for stability without tuning. Report missed targets and limitations; final acceptance requires two completed live-provider evaluations and explicit review of unmet targets. |
| EVAL-006 | Inspectable comparison results. | Dashboard shows provider/model, case counts, quality, errors, latency, tokens and cost with links to case evidence; tests cover filters, missing results and failure states. Clearly label synthetic data and mocked versus live runs. |
| EVAL-007 | Credential-free deterministic validation. | Default tests use mocks and require no API keys/network provider calls. Live runs are separate, explicitly invoked and budgeted, require external credentials, and persist real outcomes. No mock result is presented as live evidence. |

## Sprint 01 and estimates

Sprint 01 maps to execution-plan phase 01: repository, requirements, locked Python 3.12 environment, package and React/TypeScript/Vite scaffolds, smoke tests and initial CI. Phase 02 owns data contracts and storage isolation implementation. No telemetry, simulation, injection, clustering or provider integration in this sprint.

The v1.0 20-hour estimate describes the original scope; the expanded plan estimates 43.5 hours plus 15–25% contingency. These remain estimates, not actuals. Sprint 01's original estimate is 1.5 hours implementation and 0.5 hours validation; record measured intervals separately without treating wall time as human active time.
