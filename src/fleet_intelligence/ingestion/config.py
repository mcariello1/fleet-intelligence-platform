"""Role-specific configuration and an explicit inference environment allowlist."""

from collections.abc import Mapping
from typing import Annotated

from pydantic import Field, SecretStr

from fleet_intelligence.contracts.events import Contract


class IngestionConfig(Contract):
    database_dsn: SecretStr
    batch_size: Annotated[int, Field(ge=1, le=1000)] = 1000
    retry_attempts: Annotated[int, Field(ge=1, le=5)] = 3

    @classmethod
    def from_environment(cls, environment: Mapping[str, str]) -> "IngestionConfig":
        dsn = environment.get("FLEET_INGEST_DSN")
        if not dsn:
            raise ValueError("ingestion_dsn_required")
        return cls(database_dsn=SecretStr(dsn))


def intelligence_environment(environment: Mapping[str, str]) -> dict[str, str]:
    """Future process launcher must pass this result, never inherit parent os.environ."""
    dsn = environment.get("FLEET_INTELLIGENCE_DSN")
    if not dsn:
        raise ValueError("intelligence_dsn_required")
    return {"FLEET_INTELLIGENCE_DSN": dsn}
