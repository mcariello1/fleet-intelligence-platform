"""Provider-neutral source port and bounded immutable JSONL replay adapter."""

import hashlib
import os
from pathlib import Path
from types import TracebackType
from typing import Protocol, Self
from uuid import UUID

from fleet_intelligence.contracts.ingestion import MAX_BATCH_BYTES, MAX_RECORD_BYTES, Batch


class SourceUnavailable(Exception):
    def __init__(self, *, retry_after: float = 0) -> None:
        super().__init__("source_unavailable")
        self.retry_after = retry_after


class SourceInvalid(ValueError):
    pass


class Source(Protocol):
    source_id: UUID
    stream_id: UUID

    def fetch(self, cursor: str | None) -> Batch | None: ...


class JsonlSource:
    def __init__(
        self, path: Path, source_id: UUID, stream_id: UUID, batch_size: int = 1000
    ) -> None:
        if not 1 <= batch_size <= 1000:
            raise ValueError("batch_size_limit")
        self.source_id, self.stream_id, self.batch_size = source_id, stream_id, batch_size
        self._file = path.open("rb")
        try:
            before = os.fstat(self._file.fileno())
            self._fingerprint = hashlib.file_digest(self._file, "sha256").hexdigest()
            self._stat = os.fstat(self._file.fileno())
            if (before.st_size, before.st_mtime_ns) != (self._stat.st_size, self._stat.st_mtime_ns):
                raise SourceInvalid("source_changed")
        except BaseException:
            self._file.close()
            raise

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._file.close()

    def _unchanged(self) -> None:
        current = os.fstat(self._file.fileno())
        if (current.st_size, current.st_mtime_ns) != (self._stat.st_size, self._stat.st_mtime_ns):
            raise SourceInvalid("source_changed")

    def fetch(self, cursor: str | None) -> Batch | None:
        self._unchanged()
        offset = 0
        if cursor:
            parts = cursor.split(":")
            if len(parts) != 2 or parts[0] != self._fingerprint or not parts[1].isdigit():
                raise SourceInvalid("source_cursor_mismatch")
            offset = int(parts[1])
            if offset > self._stat.st_size:
                raise SourceInvalid("source_cursor_range")
        self._file.seek(offset)
        if offset and offset < self._stat.st_size:
            self._file.seek(offset - 1)
            if self._file.read(1) != b"\n":
                raise SourceInvalid("source_cursor_alignment")
        records: list[bytes] = []
        total = 0
        for _ in range(self.batch_size):
            position = self._file.tell()
            line = self._file.readline(MAX_RECORD_BYTES + 1)
            if not line:
                break
            if len(line) > MAX_RECORD_BYTES:
                raise SourceInvalid("source_record_size")
            if total + len(line) > MAX_BATCH_BYTES:
                self._file.seek(position)
                break
            records.append(line)
            total += len(line)
        self._unchanged()
        if not records:
            return None
        return Batch(
            self.source_id,
            self.stream_id,
            cursor,
            f"{self._fingerprint}:{self._file.tell()}",
            tuple(records),
        )
