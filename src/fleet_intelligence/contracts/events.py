"""Version-one observables; unknown metadata is None, never invented."""

import hashlib
import json
from datetime import UTC, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    model_validator,
)


def utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timezone_required")
    return value.astimezone(UTC)


def parse_timestamp(value: object) -> datetime:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("iso_timestamp_required")
    return datetime.fromisoformat(value)


Timestamp = Annotated[datetime, BeforeValidator(parse_timestamp), AfterValidator(utc)]
Text = Annotated[str, Field(min_length=1, max_length=120, pattern=r"^[^\x00-\x1f\x7f]+$")]
Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, allow_inf_nan=False)


class Configuration(Contract):
    firmware_version: Text | None = None
    hardware_revision: Text | None = None
    configuration_id: UUID | None = None


class Context(Contract):
    latitude: Annotated[float, Field(ge=-90, le=90)] | None = None
    longitude: Annotated[float, Field(ge=-180, le=180)] | None = None
    operating_mode: Literal["autonomous", "manual", "idle", "unknown"] = "unknown"

    @model_validator(mode="after")
    def coordinate_pair(self) -> Self:
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("coordinate_pair_required")
        return self


class Mission(Contract):
    schema_version: Literal["1.0"] = "1.0"
    mission_id: UUID
    robot_id: UUID
    started_at: Timestamp | None = None
    ended_at: Timestamp | None = None
    autonomous_duration_s: Nonnegative | None = None
    autonomous_distance_m: Nonnegative | None = None
    completeness: Literal["unknown", "partial", "complete"] = "unknown"

    @model_validator(mode="after")
    def time_order(self) -> Self:
        if self.started_at and self.ended_at:
            duration = (self.ended_at - self.started_at).total_seconds()
            if duration < 0:
                raise ValueError("mission_time_order")
            if self.autonomous_duration_s is not None and self.autonomous_duration_s > duration:
                raise ValueError("exposure_exceeds_duration")
        return self


class Event(Contract):
    schema_version: Literal["1.0"]
    event_id: UUID
    timestamp_utc: Timestamp
    robot_id: UUID  # Canonical vehicle identity; retain baseline field name.
    mission_id: UUID
    city: Text | None
    software_version: Text | None
    event_type: Literal["telemetry"]
    signal_name: Literal["speed", "network_latency", "localization_error", "camera_quality"]
    signal_value: float | None
    unit: Literal["m/s", "ms", "m", "ratio"]
    missing_reason: Literal["not_observed", "sensor_unavailable", "invalid_measurement"] | None = (
        None
    )
    disengagement: bool | None
    subsystem: Literal["navigation", "network", "perception", "vehicle"] | None = None
    correlation_id: UUID | None = None
    configuration: Configuration | None = None
    context: Context | None = None
    mission: Mission | None = None

    @model_validator(mode="after")
    def consistency(self) -> Self:
        units = {
            "speed": "m/s",
            "network_latency": "ms",
            "localization_error": "m",
            "camera_quality": "ratio",
        }
        if self.unit != units[self.signal_name]:
            raise ValueError("signal_unit_mismatch")
        if (self.signal_value is None) != (self.missing_reason is not None):
            raise ValueError("explicit_missingness_required")
        if self.signal_value is not None and self.signal_value < 0:
            raise ValueError("negative_signal")
        if self.signal_name == "camera_quality" and self.signal_value is not None:
            if self.signal_value > 1:
                raise ValueError("ratio_range")
        if self.mission and (
            self.mission.mission_id != self.mission_id or self.mission.robot_id != self.robot_id
        ):
            raise ValueError("mission_identity_mismatch")
        return self

    def canonical_json(self) -> str:
        return json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))

    def content_hash(self) -> str:
        return hashlib.sha256(self.canonical_json().encode()).hexdigest()
