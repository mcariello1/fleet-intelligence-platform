"""Deterministic source contracts, retry budgets and safe observability."""

import json
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
import pytest
from pydantic import SecretStr

from fleet_intelligence.contracts.ingestion import Batch, Outcome
from fleet_intelligence.ingestion.config import IngestionConfig, intelligence_environment
from fleet_intelligence.ingestion.service import IngestionService, RunReport
from fleet_intelligence.ingestion.sources import JsonlSource, SourceInvalid, SourceUnavailable

FIXTURE = Path(__file__).parent / "fixtures/events.jsonl"
PAYLOAD = FIXTURE.read_bytes().splitlines()[0]


class MemoryStore:
    def __init__(self) -> None:
        self.cursor: str | None = None
        self.captured: list[Batch] = []
        self.results: dict[UUID, Outcome] = {}

    def checkpoint(self, source_id: UUID, stream_id: UUID) -> str | None:
        return self.cursor

    def capture(self, batch: Batch) -> None:
        self.captured.append(batch)

    def process(self, batch: Batch) -> Outcome:
        self.cursor = batch.end
        return self.results.get(
            batch.batch_id, Outcome(batch.batch_id, len(batch.records), 0, 0, 0)
        )


class ScriptedSource:
    def __init__(self, failures: int = 0, retry_after: float = 0) -> None:
        self.source_id, self.stream_id = uuid4(), uuid4()
        self.failures, self.retry_after = failures, retry_after
        self.calls = 0
        self.batch = Batch(self.source_id, self.stream_id, None, "1", (PAYLOAD,))

    def fetch(self, cursor: str | None) -> Batch | None:
        self.calls += 1
        if self.calls <= self.failures:
            raise SourceUnavailable(retry_after=self.retry_after)
        return self.batch if cursor is None else None


def test_jsonl_resume_and_deterministic_replay() -> None:
    source_id, stream_id = uuid4(), uuid4()
    with JsonlSource(FIXTURE, source_id, stream_id, batch_size=1) as source:
        first = source.fetch(None)
        assert first
        assert first == source.fetch(None)
        second = source.fetch(first.end)
        assert second and second.start == first.end
        assert source.fetch(second.end) is None
        assert b"".join(first.records + second.records) == FIXTURE.read_bytes()
    with JsonlSource(FIXTURE, source_id, stream_id, batch_size=1) as source:
        assert source.fetch(first.end) == second


def test_file_change_and_cursor_rejected(tmp_path: Path) -> None:
    file = tmp_path / "input.jsonl"
    file.write_bytes(PAYLOAD)
    with JsonlSource(file, uuid4(), uuid4()) as source:
        with pytest.raises(SourceInvalid):
            source.fetch("wrong:0")
        first = source.fetch(None)
        assert first
        fingerprint = first.end.split(":")[0]
        for cursor in (f"{fingerprint}:999999", f"{fingerprint}:1", f"{fingerprint}:-1"):
            with pytest.raises(SourceInvalid):
                source.fetch(cursor)
        file.write_bytes(PAYLOAD + b"\n")
        with pytest.raises(SourceInvalid, match="source_changed"):
            source.fetch(None)


def test_oversized_and_empty_source(tmp_path: Path) -> None:
    file = tmp_path / "input.jsonl"
    file.write_bytes(b"x" * 65537)
    with JsonlSource(file, uuid4(), uuid4()) as source:
        with pytest.raises(SourceInvalid, match="source_record_size"):
            source.fetch(None)
    file.write_bytes(b"")
    with JsonlSource(file, uuid4(), uuid4()) as source:
        report = IngestionService(MemoryStore()).run(source)
        assert report.status == "complete" and report.records == 0


@pytest.mark.parametrize(
    "failures,delay,status,retries",
    [
        (2, 0, "complete", 2),
        (10, 0, "unavailable", 2),
        (1, 3, "unavailable", 0),
        (1, 0.5, "complete", 1),
    ],
)
def test_bounded_source_failures(failures: int, delay: float, status: str, retries: int) -> None:
    waits: list[float] = []
    source = ScriptedSource(failures, delay)
    report = IngestionService(MemoryStore(), sleep=waits.append).run(source)
    assert report.status == status and report.retries == retries
    assert len(waits) == retries and sum(waits) <= 4
    if delay == 0.5:
        assert waits == [0.5]


def test_metrics_and_logs_do_not_contain_payload(caplog: pytest.LogCaptureFixture) -> None:
    source = ScriptedSource()
    store = MemoryStore()
    store.results[source.batch.batch_id] = Outcome(source.batch.batch_id, 0, 0, 1, 0)
    caplog.set_level("INFO", logger="fleet_intelligence.ingestion")
    report = IngestionService(store).run(source)
    assert report.status == "complete_with_errors"
    assert report.records == 1 and report.rejected == 1
    assert report.elapsed_seconds >= 0 and len(report.batch_seconds) == 1
    logs = [json.loads(record.message) for record in caplog.records]
    assert logs[-1]["records"] == 1
    assert "Example City" not in caplog.text and "signal_value" not in caplog.text


def test_replayed_outcomes_not_double_counted() -> None:
    source = ScriptedSource()
    store = MemoryStore()
    store.results[source.batch.batch_id] = Outcome(source.batch.batch_id, 1, 0, 0, 0, True)
    report = IngestionService(store).run(source)
    assert report.records == 0 and report.replayed_batches == 1


def test_secret_and_truth_configuration_isolation() -> None:
    environment = {
        "FLEET_INTELLIGENCE_DSN": "reader",
        "FLEET_TRUTH_DSN": "truth-secret",
        "FLEET_ADMIN_DSN": "admin-secret",
        "FLEET_INGEST_DSN": "ingest-secret",
        "PGPASSWORD": "parent-password",
        "FLEET_TEST_ACCESS_FILE": "private-path",
    }
    assert intelligence_environment(environment) == {"FLEET_INTELLIGENCE_DSN": "reader"}
    config = IngestionConfig.from_environment(environment)
    assert "ingest-secret" not in repr(config)
    with pytest.raises(ValueError):
        IngestionConfig(database_dsn=SecretStr("x"), truth_dsn="forbidden")  # type: ignore[call-arg]
    with pytest.raises(ValueError):
        IngestionConfig.from_environment({})
    with pytest.raises(ValueError):
        intelligence_environment({})


@pytest.mark.parametrize(
    "records,start,end",
    [
        ((), None, "1"),
        ((b"x",) * 1001, None, "1"),
        ((b"x" * 65537,), None, "1"),
        ((b"x" * 65536,) * 257, None, "1"),
        ((b"x",), None, ""),
        ((b"x",), "1", "1"),
    ],
)
def test_batch_limits(records: tuple[bytes, ...], start: str | None, end: str) -> None:
    with pytest.raises(ValueError):
        Batch(uuid4(), uuid4(), start, end, records)


def test_permanent_database_error_does_not_retry() -> None:
    waits: list[float] = []
    service = IngestionService(MemoryStore(), sleep=waits.append)

    def denied() -> None:
        raise psycopg.errors.InvalidPassword("sensitive-provider-message")

    with pytest.raises(psycopg.errors.InvalidPassword):
        service._retry(denied, RunReport())
    assert waits == []


def test_connection_retries_and_source_identity_failure() -> None:
    calls = 0

    def reconnect() -> int:
        nonlocal calls
        calls += 1
        if calls < 3:
            raise psycopg.OperationalError("connection_lost")
        return calls

    report = RunReport()
    service = IngestionService(MemoryStore(), sleep=lambda _: None)
    assert service._retry(reconnect, report) == 3 and report.retries == 2
    source = ScriptedSource()
    source.batch = Batch(uuid4(), source.stream_id, None, "1", (PAYLOAD,))
    assert service.run(source).error_code == "source_or_checkpoint_invalid"


def test_source_batch_bytes_bounded(tmp_path: Path) -> None:
    file = tmp_path / "input.jsonl"
    file.write_bytes((b"x" * 65535 + b"\n") * 257)
    with JsonlSource(file, uuid4(), uuid4()) as source:
        first = source.fetch(None)
        assert first and len(first.records) == 256
        second = source.fetch(first.end)
        assert second and len(second.records) == 1


def test_invalid_limits_and_adapter_version() -> None:
    with pytest.raises(ValueError):
        IngestionService(MemoryStore(), attempts=0)
    with pytest.raises(ValueError):
        JsonlSource(FIXTURE, uuid4(), uuid4(), batch_size=0)
    with pytest.raises(ValueError):
        Batch(uuid4(), uuid4(), None, "1", (PAYLOAD,), "unsupported")


def test_safe_process_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    import os
    import subprocess
    import sys

    monkeypatch.setenv("FLEET_TRUTH_DSN", "test-secret")
    monkeypatch.setenv("FLEET_INTELLIGENCE_DSN", "reader")
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import os; assert 'FLEET_TRUTH_DSN' not in os.environ; "
            "assert os.environ['FLEET_INTELLIGENCE_DSN'] == 'reader'",
        ],
        env=intelligence_environment(os.environ),
        check=False,
        capture_output=True,
    )
    assert result.returncode == 0


def test_cli_missing_configuration_sanitized(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from fleet_intelligence.backend.ingest_cli import main

    monkeypatch.delenv("FLEET_INGEST_DSN", raising=False)
    monkeypatch.setattr(
        "sys.argv",
        ["ingest", str(FIXTURE), "--source-id", str(uuid4()), "--stream-id", str(uuid4())],
    )
    assert main() == 2
    assert json.loads(capsys.readouterr().out)["error_code"] == "configuration_or_source_invalid"


def test_source_failure_and_database_failure_are_sanitized(
    caplog: pytest.LogCaptureFixture,
) -> None:
    class UnavailableFile(ScriptedSource):
        def fetch(self, cursor: str | None) -> Batch | None:
            raise OSError("sensitive-file-name")

    class UnavailableStore(MemoryStore):
        def checkpoint(self, source_id: UUID, stream_id: UUID) -> str | None:
            raise psycopg.OperationalError("sensitive-dsn")

    caplog.set_level("INFO", logger="fleet_intelligence.ingestion")
    report = IngestionService(MemoryStore()).run(UnavailableFile())
    assert report.error_code == "source_io_error"
    report = IngestionService(UnavailableStore(), sleep=lambda _: None).run(ScriptedSource())
    assert report.error_code == "database_error" and report.retries == 2
    assert "sensitive" not in caplog.text


def test_adapter_cannot_skip_checkpoint() -> None:
    source = ScriptedSource()
    source.batch = Batch(source.source_id, source.stream_id, "unexpected", "next", (PAYLOAD,))
    assert IngestionService(MemoryStore()).run(source).error_code == "source_or_checkpoint_invalid"
