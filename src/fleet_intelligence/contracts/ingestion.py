"""Bounded immutable batches and source-neutral outcomes."""

import hashlib
import re
from dataclasses import dataclass
from uuid import UUID, uuid5

MAX_RECORD_BYTES = 65536
MAX_BATCH_BYTES = 16 * 1024 * 1024


@dataclass(frozen=True)
class Batch:
    source_id: UUID
    stream_id: UUID
    start: str | None
    end: str
    records: tuple[bytes, ...]
    adapter_version: str = "synthetic-jsonl/1.0"

    def __post_init__(self) -> None:
        if not self.records or len(self.records) > 1000:
            raise ValueError("batch_record_limit")
        if any(len(record) > MAX_RECORD_BYTES for record in self.records):
            raise ValueError("record_size_limit")
        if sum(map(len, self.records)) > MAX_BATCH_BYTES:
            raise ValueError("batch_size_limit")
        if not self.end or len(self.end) > 200 or (self.start and len(self.start) > 200):
            raise ValueError("invalid_cursor")
        if self.start == self.end:
            raise ValueError("cursor_did_not_advance")
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}/[0-9]+\.[0-9]+", self.adapter_version):
            raise ValueError("unsupported_adapter_version")

    @property
    def checksum(self) -> str:
        digest = hashlib.sha256()
        for record in self.records:
            digest.update(len(record).to_bytes(8, "big"))
            digest.update(record)
        return digest.hexdigest()

    @property
    def batch_id(self) -> UUID:
        identity = (
            f"{self.stream_id}:{self.start}:{self.end}:{self.adapter_version}:{self.checksum}"
        )
        return uuid5(self.source_id, identity)


@dataclass(frozen=True)
class Outcome:
    batch_id: UUID
    accepted: int
    duplicate: int
    rejected: int
    conflict: int
    replayed: bool = False

    @property
    def total(self) -> int:
        return self.accepted + self.duplicate + self.rejected + self.conflict
