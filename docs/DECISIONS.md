# Architectural decisions

## ADR-001 — Python 3.12 and locked environments (accepted 2026-12-02)

Use Python 3.12 per user instruction, a local `.venv`, uv and committed `uv.lock`. Pin the exact interpreter/tool versions after resolving them and verify locked installation. Avoid global project dependencies. Compatibility issues must be demonstrated before changing Python major/minor.

## ADR-002 — src package and minimal dependencies

Use one `src/fleet_intelligence` distribution to prevent accidental imports from repository-root directories and make wheel smoke tests meaningful. Keep separate backend, intelligence, simulation and evaluation namespaces. Only foundation tooling is installed now; defer analytics, database and provider SDKs until needed.

## ADR-003 — Truth isolation and provider neutrality

Forbid intelligence dependencies on simulation/evaluation code. Physical data access controls and sanitized contracts are later mandatory gates; package placement alone is insufficient. Do not select a vendor or introduce provider calls in Sprint 01.

## ADR-004 — Requirements precedence

Preserve v1.0 byte-for-byte. The approved v1.1 amendment supersedes conflicting PDF/v1.0 text: two live providers required, ≥100 healthy controls, deterministic-only runtime target. Keep the PDF as historical evidence and use local backlog IDs until a GitHub remote exists.

## ADR-005 — Frontend and CI scope

Use minimal React/TypeScript/Vite, an automated rendered-component smoke test, and a production build. Initial GitHub Actions runs foundation checks only. Integration and deterministic evaluation jobs are added with those implementations; do not represent empty suites or configured workflows as passing remote CI.

## ADR-006 — Frontend runtime and test scope

Pin Node 26.10.0 and npm 11.19.1 to the runtime available for actual local validation; use the same versions in CI. Lock React/Vite/TypeScript and Vitest dependencies with npm. jsdom component tests check accessible page identity and honest empty state; a real browser workflow belongs to the later dashboard phase. The foundation has no network API calls and no browser secrets.

## ADR-007 — CI and secret checks

Use separate Python, frontend and repository-check jobs on Ubuntu 24.04; pin actions to upstream release commit IDs and uv/Node/npm to locally tested versions. Download actionlint and Gitleaks with explicit SHA-256 verification. Disable credential persistence in checkout and grant contents-read only. No deployment, API calls or live provider credentials are configured. Local workflow lint and local test execution cannot establish remote CI success or branch protection.
