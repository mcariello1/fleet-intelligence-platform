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

## ADR-008 — Sprint 02 consolidation (approved 2026-12-02)

Combine phase 02 architecture/contracts/isolation and phase 05 ingestion. Synthetic hand-authored fixtures replace the not-yet-built generator dependency for this increment; generator integration remains a later gate. No external telemetry providers are required. The two live LLM providers remain mandatory in phases 09–10. Executable incident/feature/cluster/investigation contracts are deferred to consuming phases.

## ADR-009 — Contracts, metadata and persistence (approved 2026-12-02)

Use closed, strict Pydantic contracts and versioned SQL migrations with PostgreSQL, separate telemetry/truth databases and restricted login roles. No ORM or broker. Stable UUID robot (vehicle), mission, event and optional correlation IDs must not carry labels. Metadata is explicitly optional, with no arbitrary metadata bag. Mission exposure snapshots record autonomous seconds/meters and stated completeness, not inferred totals. Event time and receipt time are separate. No simulation or downstream analysis is introduced.

Contract v1 accepts four initial observable signal types and explicit unit conversions. Additions require reviewed schema/normalizer versions and contract tests; unknown versions fail closed. A normalized event's canonical hash excludes ingestion time and raw formatting. Identity conflict policy is immutable first accepted content, with later conflicting content quarantined. Adapter files and source labels are not evidence identifiers.

References: Pydantic validators https://docs.pydantic.dev/latest/concepts/validators/ ; PostgreSQL 18 privileges https://www.postgresql.org/docs/18/ddl-priv.html .

## ADR-010 — Transaction, replay and access boundaries (Sprint 02)

Use bounded batches (1,000 records, 64 KiB per record, 16 MiB total). Store raw before processing; atomically commit normalized events, classifications and checkpoint. Classify every record as accepted, duplicate, rejected or identity conflict. Per-source advisory serialization plus unique keys covers concurrent replay. Independent stream UUIDs permit historical replay against the same source identity. Identical committed batch retries return the persisted outcome marked replayed. Changed input at a checkpoint is an error, never silent skipping.

Separate database roles have no inheritance, superuser, role-creation or database-creation rights. Bootstrap runs only against a new dedicated cluster and refuses to reuse existing roles. Runtime credentials are generated independently and stored only in ignored, mode-0600 local files. PostgreSQL administrative users remain trusted operators; this is not protection against a compromised database administrator or shared OS administrator.

## ADR-011 — Local source, operational limits and runtime configuration

Initial adapter reads immutable synthetic JSONL, preserves line bytes, hashes file contents, and resumes with hash/byte-offset cursors. Source/stream IDs are operator-supplied UUIDs, never filenames; a new stream UUID replays the same source without changing event identity. Oversized source records fail before checkpoint advancement; contract-invalid bounded records enter restricted quarantine. No arbitrary source metadata is logged.

At most five attempts (default three), exponential waits capped at two seconds each; longer provider-requested backoff yields explicit unavailability. PostgreSQL connection/statement/lock timeouts are 5/10/5 seconds. Retry only transient connection/resource/transaction errors; no authentication retries, no synthetic fallback. JSON logs expose counts and opaque batch IDs, not exception text or payloads. Runtime ingestion reads only its DSN; future inference launchers must use the tested explicit environment allowlist. Administrative access files are operator/test artifacts and must never be mounted in inference processes.

Optional Compose runs only PostgreSQL; native PostgreSQL is also supported. The benchmark replicates a neutral fixture with deterministic UUIDs; it is a load fixture, not a telemetry simulator or performance proof for downstream analysis.

## ADR-012 — Decoder evolution and concurrent stream ownership

Raw adapters and decoders have a typed boundary: a decoder maps preserved source bytes into the neutral Event contract. Adapter names/versions are validated identifiers, not a hardcoded provider list. The default decoder supports synthetic JSONL; a differently wrapped test adapter proves equivalent normalized output without discarding original bytes. Recovery must use the normalization version recorded at raw capture; changing it fails explicitly rather than misreporting provenance.

Acquire the stream lock before the source lock, in separate advisory-lock namespaces. This prevents two sources claiming the same stream concurrently. Event uniqueness remains enforced in SQL. Contracts reject control characters before JSONB insertion so an invalid text record does not abort valid sibling records. No external adapter or new domain requirement is introduced.
