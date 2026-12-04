"""Versioned raw-record mapping port; adapters never replace stored source bytes."""

from typing import Protocol

from fleet_intelligence.contracts.events import Event
from fleet_intelligence.ingestion.normalization import NORMALIZATION_VERSION, normalize


class Decoder(Protocol):
    adapter_version: str
    normalization_version: str

    def decode(self, payload: bytes) -> Event: ...


class SyntheticJsonDecoder:
    adapter_version = "synthetic-jsonl/1.0"
    normalization_version = NORMALIZATION_VERSION

    def decode(self, payload: bytes) -> Event:
        return normalize(payload)
