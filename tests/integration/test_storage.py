"""Real transactions, concurrency, lineage and least-privilege failures."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from fleet_intelligence.contracts.ingestion import Batch
from fleet_intelligence.storage.migrate import migrate
from fleet_intelligence.storage.postgres import CheckpointConflict, PostgresStore
from fleet_intelligence.storage.provision import DatabaseAccess

pytestmark = pytest.mark.integration
PAYLOAD = (Path(__file__).parents[1] / "fixtures/events.jsonl").read_bytes().splitlines()[0]


def batch(records: tuple[bytes, ...] = (PAYLOAD,)) -> Batch:
    return Batch(uuid4(), uuid4(), None, "1", records)


def test_valid_malformed_duplicates_and_provenance(access: DatabaseAccess) -> None:
    store = PostgresStore(access.ingest)
    item = batch((PAYLOAD, b"not-json", PAYLOAD))
    store.capture(item)
    result = store.process(item)
    assert (result.accepted, result.duplicate, result.rejected, result.conflict) == (1, 1, 1, 0)
    assert result.total == 3
    assert store.checkpoint(item.source_id, item.stream_id) == "1"
    assert store.process(item).replayed
    with psycopg.connect(access.admin_telemetry) as conn:
        row = conn.execute(
            """SELECT b.payload[e.raw_ordinal+1],e.document,b.checksum,
            e.ingested_at>b.received_at FROM telemetry.events e JOIN restricted.batches b
            ON b.batch_id=e.raw_batch_id WHERE e.source_id=%s""",
            (item.source_id,),
        ).fetchone()
        assert row and bytes(row[0]) == PAYLOAD and row[1]["signal_value"] == 10.0
        assert row[2] == item.checksum and row[3]
        assert conn.execute(
            "SELECT count(*) FROM restricted.quarantine WHERE batch_id=%s", (item.batch_id,)
        ).fetchone() == (1,)


def test_replay_and_conflict(access: DatabaseAccess) -> None:
    store = PostgresStore(access.ingest)
    first = batch()
    store.capture(first)
    assert store.process(first).accepted == 1
    replay = Batch(first.source_id, uuid4(), None, "1", (PAYLOAD,))
    store.capture(replay)
    assert store.process(replay).duplicate == 1
    changed = json.loads(PAYLOAD)
    changed["signal_value"] = 72
    conflict = Batch(first.source_id, first.stream_id, "1", "2", (json.dumps(changed).encode(),))
    store.capture(conflict)
    assert store.process(conflict).conflict == 1
    with psycopg.connect(access.intelligence) as conn:
        assert conn.execute(
            "SELECT document->>'signal_value' FROM telemetry.events WHERE source_id=%s",
            (first.source_id,),
        ).fetchone() == ("10.0",)


def test_concurrent_duplicate_handling(access: DatabaseAccess) -> None:
    store = PostgresStore(access.ingest)
    first = batch()
    second = Batch(first.source_id, uuid4(), None, "1", first.records)
    for item in (first, second):
        store.capture(item)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(store.process, [first, second]))
    assert sum(r.accepted for r in results) == 1
    assert sum(r.duplicate for r in results) == 1
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert all(r.replayed for r in pool.map(store.process, [first, first]))


def test_rollback_retains_raw_and_recovers_checkpoint(access: DatabaseAccess) -> None:
    def fail() -> None:
        raise RuntimeError("injected_transaction_failure")

    store = PostgresStore(access.ingest, before_commit=fail)
    item = batch()
    store.capture(item)
    with pytest.raises(RuntimeError, match="injected_transaction_failure"):
        store.process(item)
    assert store.checkpoint(item.source_id, item.stream_id) is None
    with psycopg.connect(access.admin_telemetry) as conn:
        assert conn.execute(
            "SELECT completed_at FROM restricted.batches WHERE batch_id=%s", (item.batch_id,)
        ).fetchone() == (None,)
        assert conn.execute(
            "SELECT count(*) FROM restricted.outcomes WHERE batch_id=%s", (item.batch_id,)
        ).fetchone() == (0,)
        assert conn.execute(
            "SELECT count(*) FROM telemetry.events WHERE source_id=%s", (item.source_id,)
        ).fetchone() == (0,)
    assert PostgresStore(access.ingest).process(item).accepted == 1


def test_cursor_conflict_and_capture_requirement(access: DatabaseAccess) -> None:
    store = PostgresStore(access.ingest)
    item = batch()
    with pytest.raises(ValueError, match="raw_capture_required"):
        store.process(item)
    store.capture(item)
    store.process(item)
    stale = Batch(item.source_id, item.stream_id, None, "2", item.records)
    store.capture(stale)
    with pytest.raises(CheckpointConflict):
        store.process(stale)
    with pytest.raises(CheckpointConflict):
        store.checkpoint(uuid4(), item.stream_id)


@pytest.mark.parametrize("role", ["ingest", "intelligence"])
def test_truth_connect_denied(access: DatabaseAccess, role: str) -> None:
    with pytest.raises(psycopg.OperationalError, match="permission denied for database"):
        psycopg.connect(make_conninfo(getattr(access, role), dbname="fleet_truth"))


@pytest.mark.parametrize(
    "relation",
    [
        "restricted.batches",
        "restricted.outcomes",
        "restricted.quarantine",
        "restricted.checkpoints",
        "migrations.versions",
    ],
)
def test_intelligence_restricted_reads_denied(access: DatabaseAccess, relation: str) -> None:
    from psycopg import sql

    with psycopg.connect(access.intelligence) as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(
                sql.SQL("SELECT * FROM {} LIMIT 1").format(sql.Identifier(*relation.split(".")))
            )
        conn.rollback()
        assert conn.execute("SELECT count(*) FROM telemetry.events").fetchone() is not None


def test_role_and_write_escalation_denied(access: DatabaseAccess) -> None:
    with psycopg.connect(access.intelligence) as conn:
        for statement in (
            "SET ROLE fleet_scorer",
            "SET ROLE fleet_ingest",
            "DELETE FROM telemetry.events",
            "CREATE SCHEMA bypass",
        ):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute(statement)
            conn.rollback()
    with psycopg.connect(access.ingest) as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("SET ROLE fleet_scorer")
        conn.rollback()
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("UPDATE restricted.batches SET payload=ARRAY[]::bytea[]")


def test_separate_authenticated_credentials(access: DatabaseAccess) -> None:
    with pytest.raises(psycopg.OperationalError, match="password authentication failed"):
        psycopg.connect(make_conninfo(access.intelligence, password="deliberately-incorrect"))
    with psycopg.connect(access.scorer) as conn:
        assert conn.execute("SELECT count(*) FROM truth.records").fetchone() == (0,)
    with pytest.raises(psycopg.OperationalError, match="permission denied for database"):
        psycopg.connect(make_conninfo(access.scorer, dbname="fleet_telemetry"))


def test_migrations_repeat_and_detect_drift(access: DatabaseAccess) -> None:
    migrate(access.admin_telemetry, "telemetry")
    migrate(access.admin_truth, "truth")
    with psycopg.connect(access.admin_telemetry) as conn:
        row = conn.execute(
            "SELECT checksum FROM migrations.versions WHERE name='001_telemetry.sql'"
        )
        checksum = row.fetchone()
        assert checksum
        conn.execute("UPDATE migrations.versions SET checksum='invalid'")
    try:
        with pytest.raises(ValueError, match="migration_checksum_mismatch"):
            migrate(access.admin_telemetry, "telemetry")
    finally:
        with psycopg.connect(access.admin_telemetry) as conn:
            conn.execute("UPDATE migrations.versions SET checksum=%s", (checksum[0],))


def test_jsonl_service_resume_and_historical_replay(access: DatabaseAccess) -> None:
    from fleet_intelligence.ingestion.service import IngestionService
    from fleet_intelligence.ingestion.sources import JsonlSource

    store = PostgresStore(access.ingest)
    source_id, stream_id = uuid4(), uuid4()
    path = Path(__file__).parents[1] / "fixtures/events.jsonl"
    with JsonlSource(path, source_id, stream_id, batch_size=1) as source:
        result = IngestionService(store).run(source)
        assert result.accepted == 2 and result.batches == 2
    with JsonlSource(path, source_id, stream_id) as source:
        assert IngestionService(store).run(source).records == 0
    with JsonlSource(path, source_id, uuid4()) as source:
        result = IngestionService(store).run(source)
        assert result.accepted == 0 and result.duplicate == 2


def test_truth_field_rejected_and_hidden_from_reader(access: DatabaseAccess) -> None:
    # Deliberately adversarial payload exists only in the security test, not ordinary fixtures.
    payload = json.loads(PAYLOAD)
    payload["scenario_id"] = str(uuid4())
    item = batch((json.dumps(payload).encode(),))
    store = PostgresStore(access.ingest)
    store.capture(item)
    assert store.process(item).rejected == 1
    with psycopg.connect(access.intelligence) as conn:
        assert conn.execute(
            "SELECT count(*) FROM telemetry.events WHERE source_id=%s", (item.source_id,)
        ).fetchone() == (0,)


def test_cli_success(
    access: DatabaseAccess, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from fleet_intelligence.backend.ingest_cli import main

    monkeypatch.setenv("FLEET_INGEST_DSN", access.ingest)
    path = Path(__file__).parents[1] / "fixtures/events.jsonl"
    monkeypatch.setattr(
        "sys.argv", ["ingest", str(path), "--source-id", str(uuid4()), "--stream-id", str(uuid4())]
    )
    assert main() == 0
    assert json.loads(capsys.readouterr().out)["accepted"] == 2


def test_concurrent_stream_source_collision(access: DatabaseAccess) -> None:
    store = PostgresStore(access.ingest)
    first = batch()
    second = Batch(uuid4(), first.stream_id, None, "1", first.records)
    for item in (first, second):
        store.capture(item)

    def attempt(item: Batch) -> str:
        try:
            store.process(item)
            return "accepted"
        except CheckpointConflict:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, [first, second])) == ["accepted", "conflict"]


def test_invalid_database_text_does_not_abort_valid_rows(access: DatabaseAccess) -> None:
    malformed = json.loads(PAYLOAD)
    malformed["city"] = "invalid\u0000text"
    item = batch((json.dumps(malformed).encode(), PAYLOAD))
    store = PostgresStore(access.ingest)
    store.capture(item)
    result = store.process(item)
    assert result.accepted == 1 and result.rejected == 1


def test_alternate_adapter_preserves_original_raw(access: DatabaseAccess) -> None:
    from fleet_intelligence.contracts.events import Event
    from fleet_intelligence.ingestion.normalization import normalize

    class EnvelopeDecoder:
        adapter_version = "test-envelope/1.0"
        normalization_version = "1.0"

        def decode(self, payload: bytes) -> Event:
            value = json.loads(payload)
            return normalize(json.dumps(value["observation"]).encode())

    raw = json.dumps({"observation": json.loads(PAYLOAD)}).encode()
    item = Batch(uuid4(), uuid4(), None, "1", (raw,), "test-envelope/1.0")
    with pytest.raises(ValueError, match="adapter_decoder_mismatch"):
        PostgresStore(access.ingest).capture(item)
    store = PostgresStore(access.ingest, decoder=EnvelopeDecoder())
    store.capture(item)
    assert store.process(item).accepted == 1
    with psycopg.connect(access.admin_telemetry) as conn:
        row = conn.execute(
            "SELECT payload[1],adapter_version FROM restricted.batches WHERE batch_id=%s",
            (item.batch_id,),
        ).fetchone()
        assert row and bytes(row[0]) == raw and row[1] == "test-envelope/1.0"
    with psycopg.connect(access.intelligence) as conn:
        assert conn.execute(
            "SELECT document->>'signal_value' FROM telemetry.events WHERE source_id=%s",
            (item.source_id,),
        ).fetchone() == ("10.0",)


def test_recovery_requires_original_normalizer_version(access: DatabaseAccess) -> None:
    from fleet_intelligence.ingestion.decoders import SyntheticJsonDecoder

    class ChangedDecoder(SyntheticJsonDecoder):
        normalization_version = "2.0"

    item = batch()
    PostgresStore(access.ingest).capture(item)
    with pytest.raises(ValueError, match="normalization_version_mismatch"):
        PostgresStore(access.ingest, decoder=ChangedDecoder()).process(item)
    assert PostgresStore(access.ingest).process(item).accepted == 1
