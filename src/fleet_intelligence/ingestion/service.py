"""Bounded orchestration, sanitized status logging and reconciled run metrics."""

import json
import logging
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from functools import partial
from typing import TypeVar

import psycopg

from fleet_intelligence.ingestion.sources import Source, SourceInvalid, SourceUnavailable
from fleet_intelligence.storage.interfaces import Store
from fleet_intelligence.storage.postgres import CheckpointConflict

T = TypeVar("T")
LOGGER = logging.getLogger("fleet_intelligence.ingestion")


@dataclass
class RunReport:
    status: str = "running"
    error_code: str | None = None
    batches: int = 0
    replayed_batches: int = 0
    accepted: int = 0
    duplicate: int = 0
    rejected: int = 0
    conflict: int = 0
    retries: int = 0
    elapsed_seconds: float = 0
    batch_seconds: list[float] = field(default_factory=list)

    @property
    def records(self) -> int:
        return self.accepted + self.duplicate + self.rejected + self.conflict

    def summary(self) -> dict[str, object]:
        result = asdict(self)
        result.pop("batch_seconds")
        result["records"] = self.records
        result["records_per_second"] = (
            self.records / self.elapsed_seconds if self.elapsed_seconds else 0
        )
        return result


class IngestionService:
    def __init__(
        self,
        store: Store,
        *,
        attempts: int = 3,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        if not 1 <= attempts <= 5:
            raise ValueError("retry_attempt_limit")
        self.store, self.attempts, self.sleep, self.clock = store, attempts, sleep, clock

    def _retry(self, operation: Callable[[], T], report: RunReport) -> T:
        for attempt in range(self.attempts):
            try:
                return operation()
            except (SourceUnavailable, psycopg.OperationalError) as error:
                # Authentication/authorization and schema errors never become retry loops.
                if isinstance(error, psycopg.OperationalError) and error.sqlstate:
                    if not error.sqlstate.startswith(("08", "40", "53", "55", "57")):
                        raise
                if attempt + 1 == self.attempts:
                    raise
                delay = max(
                    0.1 * 2**attempt,
                    error.retry_after if isinstance(error, SourceUnavailable) else 0,
                )
                # A longer requested provider backoff fails explicitly, never retries early.
                if delay > 2 or delay < 0:
                    raise
                report.retries += 1
                self.sleep(delay)
        raise AssertionError("unreachable")

    def run(self, source: Source) -> RunReport:
        report = RunReport()
        start = self.clock()
        try:
            cursor = self._retry(
                lambda: self.store.checkpoint(source.source_id, source.stream_id), report
            )
            while True:
                batch_start = self.clock()
                batch = self._retry(partial(source.fetch, cursor), report)
                if batch is None:
                    break
                if batch.source_id != source.source_id or batch.stream_id != source.stream_id:
                    raise SourceInvalid("source_identity_changed")
                if batch.start != cursor:
                    raise SourceInvalid("source_cursor_changed")
                self._retry(partial(self.store.capture, batch), report)
                outcome = self._retry(partial(self.store.process, batch), report)
                if outcome.replayed:
                    report.replayed_batches += 1
                else:
                    report.accepted += outcome.accepted
                    report.duplicate += outcome.duplicate
                    report.rejected += outcome.rejected
                    report.conflict += outcome.conflict
                report.batches += 1
                report.batch_seconds.append(self.clock() - batch_start)
                LOGGER.info(
                    json.dumps(
                        {
                            "event": "batch_complete",
                            "batch_id": str(batch.batch_id),
                            "records": outcome.total,
                            "replayed": outcome.replayed,
                        }
                    )
                )
                cursor = batch.end
            report.status = (
                "complete_with_errors" if report.rejected or report.conflict else "complete"
            )
        except SourceUnavailable:
            report.status, report.error_code = "unavailable", "source_unavailable"
        except (SourceInvalid, CheckpointConflict):
            report.status, report.error_code = "failed", "source_or_checkpoint_invalid"
        except psycopg.Error:
            report.status, report.error_code = "failed", "database_error"
        except OSError:
            report.status, report.error_code = "unavailable", "source_io_error"
        finally:
            report.elapsed_seconds = self.clock() - start
        LOGGER.info(json.dumps({"event": "ingestion_run", **report.summary()}))
        return report
