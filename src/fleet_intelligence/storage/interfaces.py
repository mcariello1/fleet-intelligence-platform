"""Small persistence port consumed by orchestration."""

from typing import Protocol
from uuid import UUID

from fleet_intelligence.contracts.ingestion import Batch, Outcome


class Store(Protocol):
    def checkpoint(self, source_id: UUID, stream_id: UUID) -> str | None: ...
    def capture(self, batch: Batch) -> None: ...
    def process(self, batch: Batch) -> Outcome: ...
