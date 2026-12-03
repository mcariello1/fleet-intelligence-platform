# Architecture

## Sprint 01 foundation

One installable Python distribution (`fleet-intelligence`) exposes the `fleet_intelligence` namespace from `src/`. React/TypeScript/Vite lives in `frontend/`. No business logic or data contracts exist yet.

Planned flow: simulator → validated event store → incident windows → features → clustering/rules → evidence tools → provider-neutral investigation → API/dashboard.

Evaluation truth → independent scorer → comparison results. Truth must never enter intelligence inputs. Intelligence may not import simulation/evaluation modules. Directory boundaries and an import guard are foundation checks, not proof of runtime data isolation. Phase 02 will design separate credentials/storage and test denied access; later phases test payloads, logs, IDs and prompts for leakage.

Shared data contracts will be designed in phase 02 in a neutral module. Backend composes components; providers depend on neutral contracts, never vice versa. Evaluation orchestration can invoke inference with sanitized inputs, then score using isolated truth. The intelligence process must not receive truth credentials or mount truth fixtures.

The frontend currently communicates with no API. No PostgreSQL, Docker services or vendor SDKs are required for Sprint 01. Mock and live evidence will have distinct manifests and reporting.

## Sprint 02 storage boundary

Source-neutral batch → durable restricted raw capture → normalization/schema validation → atomic normalized events, per-record outcomes and checkpoint. Raw capture survives a failed processing transaction. Each source is serialized with a transaction advisory lock; unique `(source_id,event_id)` enforces idempotency. First accepted content is immutable; same-content replay is a duplicate and different content is a conflict. Raw batches retain exact record bytes and a length-prefixed SHA-256; normalized events reference batch/ordinal via a foreign key. Receipt and persistence timestamps are separate from event time.

`fleet_telemetry`: restricted raw/outcomes/quarantine/checkpoints plus normalized `telemetry.events`. `fleet_truth`: an empty scorer-only storage boundary. Admin runs checksummed SQL migrations; runtime roles cannot migrate. Ingest can insert/read telemetry and raw processing state, but cannot mutate raw payloads. Intelligence can only SELECT normalized events. Neither can CONNECT to truth or SET ROLE to scorer. Scorer cannot CONNECT to telemetry. PUBLIC database access is revoked; passwords differ; bootstrap administrative credentials never belong in inference configuration.

Mission exposure is an optional event snapshot, not an aggregation engine. Future incident → feature → cluster → investigation contracts will consume normalized observables only; this sprint does not implement them. Future scorer orchestration must explicitly receive sanitized evidence alongside separately authorized truth; do not broaden the inference role to facilitate evaluation.
