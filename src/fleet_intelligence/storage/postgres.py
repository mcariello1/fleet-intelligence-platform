"""Durable raw capture, transactional classification and checkpoint advancement."""

import json
from collections.abc import Callable
from uuid import UUID

import psycopg
from psycopg.conninfo import make_conninfo
from psycopg.types.json import Jsonb

from fleet_intelligence.contracts.ingestion import Batch, Outcome
from fleet_intelligence.ingestion.decoders import Decoder, SyntheticJsonDecoder


class CheckpointConflict(ValueError):
    """Source changed, cursor raced or stream identity was reused incorrectly."""


class PostgresStore:
    def __init__(
        self,
        dsn: str,
        *,
        decoder: Decoder | None = None,
        before_commit: Callable[[], None] | None = None,
    ) -> None:
        self._dsn = make_conninfo(
            dsn, connect_timeout=5, options="-c statement_timeout=10000 -c lock_timeout=5000"
        )
        self._before_commit = before_commit
        self._decoder = decoder if decoder is not None else SyntheticJsonDecoder()

    def checkpoint(self, source_id: UUID, stream_id: UUID) -> str | None:
        with psycopg.connect(self._dsn) as conn:
            row = conn.execute(
                "SELECT source_id, cursor_value FROM restricted.checkpoints WHERE stream_id=%s",
                (stream_id,),
            ).fetchone()
            if row and row[0] != source_id:
                raise CheckpointConflict("stream_source_mismatch")
            return str(row[1]) if row else None

    def _check_decoder(self, batch: Batch) -> None:
        if batch.adapter_version != self._decoder.adapter_version:
            raise ValueError("adapter_decoder_mismatch")

    def capture(self, batch: Batch) -> None:
        self._check_decoder(batch)
        with psycopg.connect(self._dsn) as conn:
            conn.execute(
                """INSERT INTO restricted.batches
                (batch_id,source_id,stream_id,cursor_start,cursor_end,adapter_version,
                 normalization_version,payload,checksum)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                (
                    batch.batch_id,
                    batch.source_id,
                    batch.stream_id,
                    batch.start,
                    batch.end,
                    batch.adapter_version,
                    self._decoder.normalization_version,
                    list(batch.records),
                    batch.checksum,
                ),
            )

    def process(self, batch: Batch) -> Outcome:
        self._check_decoder(batch)
        with psycopg.connect(self._dsn) as conn:
            # Serialize per source, including independent replay streams. Different sources
            # remain independent; database uniqueness is the final identity constraint.
            # Stream ownership must also serialize across different source IDs.
            conn.execute("SELECT pg_advisory_xact_lock(2,hashtext(%s))", (str(batch.stream_id),))
            conn.execute("SELECT pg_advisory_xact_lock(1,hashtext(%s))", (str(batch.source_id),))
            raw = conn.execute(
                "SELECT checksum, completed_at, normalization_version FROM restricted.batches "
                "WHERE batch_id=%s",
                (batch.batch_id,),
            ).fetchone()
            if not raw or raw[0] != batch.checksum:
                raise ValueError("raw_capture_required")
            if raw[2] != self._decoder.normalization_version:
                raise ValueError("normalization_version_mismatch")
            if raw[1] is not None:
                return self._outcome(conn, batch.batch_id, replayed=True)
            previous = conn.execute(
                "SELECT source_id,cursor_value FROM restricted.checkpoints WHERE stream_id=%s",
                (batch.stream_id,),
            ).fetchone()
            if (previous and previous[0] != batch.source_id) or (
                previous[1] if previous else None
            ) != batch.start:
                raise CheckpointConflict("checkpoint_conflict")
            with conn.cursor().copy("""COPY restricted.outcomes
                (batch_id,ordinal,event_id,content_hash,document,status,error_code)
                FROM STDIN""") as copy:
                for ordinal, payload in enumerate(batch.records):
                    try:
                        event = self._decoder.decode(payload)
                    except (ValueError, UnicodeError, RecursionError, OverflowError):
                        copy.write_row(
                            (
                                batch.batch_id,
                                ordinal,
                                None,
                                None,
                                None,
                                "rejected",
                                "invalid_contract",
                            )
                        )
                    else:
                        copy.write_row(
                            (
                                batch.batch_id,
                                ordinal,
                                event.event_id,
                                event.content_hash(),
                                Jsonb(json.loads(event.canonical_json())),
                                "pending",
                                None,
                            )
                        )
            conn.execute(
                """INSERT INTO telemetry.events
                (source_id,event_id,timestamp_utc,robot_id,mission_id,content_hash,document,
                 raw_batch_id,raw_ordinal)
                SELECT %s,event_id,(document->>'timestamp_utc')::timestamptz,
                       (document->>'robot_id')::uuid,(document->>'mission_id')::uuid,
                       content_hash,document,batch_id,ordinal
                FROM (SELECT DISTINCT ON (event_id) * FROM restricted.outcomes
                      WHERE batch_id=%s AND status='pending' ORDER BY event_id,ordinal) candidates
                ON CONFLICT (source_id,event_id) DO NOTHING""",
                (batch.source_id, batch.batch_id),
            )
            conn.execute(
                """UPDATE restricted.outcomes o SET
                status=CASE WHEN e.raw_batch_id=o.batch_id AND e.raw_ordinal=o.ordinal
                            THEN 'accepted' WHEN e.content_hash=o.content_hash
                            THEN 'duplicate' ELSE 'conflict' END,
                error_code=CASE WHEN e.content_hash<>o.content_hash THEN 'identity_conflict' END
                FROM telemetry.events e WHERE o.batch_id=%s AND o.status='pending'
                    AND e.source_id=%s AND e.event_id=o.event_id""",
                (batch.batch_id, batch.source_id),
            )
            conn.execute(
                """INSERT INTO restricted.checkpoints VALUES (%s,%s,%s,%s)
                ON CONFLICT (stream_id) DO UPDATE SET cursor_value=excluded.cursor_value,
                    batch_id=excluded.batch_id""",
                (batch.stream_id, batch.source_id, batch.end, batch.batch_id),
            )
            conn.execute(
                "UPDATE restricted.batches SET completed_at=clock_timestamp() WHERE batch_id=%s",
                (batch.batch_id,),
            )
            result = self._outcome(conn, batch.batch_id)
            if result.total != len(batch.records):
                raise RuntimeError("outcome_accounting_failure")
            if self._before_commit:
                self._before_commit()
            return result

    @staticmethod
    def _outcome(
        conn: psycopg.Connection[tuple[object, ...]], batch_id: UUID, replayed: bool = False
    ) -> Outcome:
        counts = {
            str(row[0]): int(str(row[1]))
            for row in conn.execute(
                "SELECT status,count(*) FROM restricted.outcomes WHERE batch_id=%s GROUP BY status",
                (batch_id,),
            ).fetchall()
        }
        return Outcome(
            batch_id,
            counts.get("accepted", 0),
            counts.get("duplicate", 0),
            counts.get("rejected", 0),
            counts.get("conflict", 0),
            replayed,
        )
