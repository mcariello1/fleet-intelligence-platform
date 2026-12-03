# Architecture

## Sprint 01 foundation

One installable Python distribution (`fleet-intelligence`) exposes the `fleet_intelligence` namespace from `src/`. React/TypeScript/Vite lives in `frontend/`. No business logic or data contracts exist yet.

Planned flow: simulator → validated event store → incident windows → features → clustering/rules → evidence tools → provider-neutral investigation → API/dashboard.

Evaluation truth → independent scorer → comparison results. Truth must never enter intelligence inputs. Intelligence may not import simulation/evaluation modules. Directory boundaries and an import guard are foundation checks, not proof of runtime data isolation. Phase 02 will design separate credentials/storage and test denied access; later phases test payloads, logs, IDs and prompts for leakage.

Shared data contracts will be designed in phase 02 in a neutral module. Backend composes components; providers depend on neutral contracts, never vice versa. Evaluation orchestration can invoke inference with sanitized inputs, then score using isolated truth. The intelligence process must not receive truth credentials or mount truth fixtures.

The frontend currently communicates with no API. No PostgreSQL, Docker services or vendor SDKs are required for Sprint 01. Mock and live evidence will have distinct manifests and reporting.
