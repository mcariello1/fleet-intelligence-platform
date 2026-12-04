"""Hand-calculated normalization, identity and missingness examples."""

import json
from datetime import UTC
from pathlib import Path

import pytest

from fleet_intelligence.contracts.events import Event, Mission
from fleet_intelligence.ingestion.normalization import normalize

FIXTURE = Path(__file__).parent / "fixtures/events.jsonl"


def record() -> dict[str, object]:
    value: dict[str, object] = json.loads(FIXTURE.read_bytes().splitlines()[0])
    return value


def test_normalize_and_canonical_replay() -> None:
    event = normalize(FIXTURE.read_bytes().splitlines()[0])
    assert event.signal_value == 10.0
    assert event.timestamp_utc.hour == 12
    assert event.timestamp_utc.tzinfo == UTC
    assert event.unit == "m/s"
    assert normalize(event.canonical_json().encode()).content_hash() == event.content_hash()
    assert event.configuration is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("timestamp_utc", "2026-12-01T12:00:00"),
        ("timestamp_utc", 123),
        ("timestamp_utc", "2026-02-30T12:00:00Z"),
        ("unit", "kg"),
        ("event_id", "fault-label"),
        ("schema_version", "2.0"),
        ("signal_value", "3"),
        ("signal_value", True),
        ("signal_value", float("nan")),
        ("signal_value", float("inf")),
        ("signal_value", -1),
        ("disengagement", "false"),
        ("unexpected", "value"),
        ("signal_value", None),
        ("missing_reason", "not_observed"),
        ("context", {"latitude": 10.0}),
    ],
)
def test_reject_invalid(field: str, value: object) -> None:
    data = record()
    data[field] = value
    with pytest.raises(ValueError):
        normalize(json.dumps(data).encode())


@pytest.mark.parametrize(
    "signal,unit,value,expected",
    [
        ("network_latency", "s", 0.2, 200),
        ("localization_error", "cm", 50, 0.5),
        ("camera_quality", "%", 75, 0.75),
    ],
)
def test_units(signal: str, unit: str, value: float, expected: float) -> None:
    data = record() | {"signal_name": signal, "unit": unit, "signal_value": value}
    assert normalize(json.dumps(data).encode()).signal_value == expected


def test_missing_is_not_zero() -> None:
    data = record() | {"signal_value": None, "missing_reason": "not_observed"}
    assert normalize(json.dumps(data).encode()).signal_value is None
    data.update(signal_value=0, missing_reason=None)
    assert normalize(json.dumps(data).encode()).signal_value == 0


def test_duplicate_keys_rejected() -> None:
    with pytest.raises(ValueError, match="duplicate_json_key"):
        normalize(b'{"unit":"m", "unit":"ms"}')


def test_mission_exposure_and_identity() -> None:
    data = record()
    mission = {
        "mission_id": data["mission_id"],
        "robot_id": data["robot_id"],
        "started_at": "2026-12-01T12:00:00Z",
        "ended_at": "2026-12-01T12:01:00Z",
        "autonomous_duration_s": 60,
        "autonomous_distance_m": 100,
    }
    assert Mission.model_validate_json(json.dumps(mission)).autonomous_duration_s == 60
    data["mission"] = mission
    assert normalize(json.dumps(data).encode()).mission is not None
    mission["autonomous_duration_s"] = 61
    with pytest.raises(ValueError):
        normalize(json.dumps(data).encode())
    mission["autonomous_duration_s"] = 60
    mission["robot_id"] = "00000000-0000-4000-8000-000000000099"
    with pytest.raises(ValueError):
        normalize(json.dumps(data).encode())


def test_schema_is_closed_and_versioned() -> None:
    schema = Event.model_json_schema()
    assert schema["additionalProperties"] is False
    assert schema["properties"]["schema_version"]["const"] == "1.0"


@pytest.mark.parametrize("payload", [b"[]", b'{"unit":"m"}', b"\xff"])
def test_non_event_input(payload: bytes) -> None:
    with pytest.raises(ValueError):
        normalize(payload)


def test_coordinate_ranges_and_camera_bounds() -> None:
    data = record() | {"context": {"latitude": 91.0, "longitude": 0.0}}
    with pytest.raises(ValueError):
        normalize(json.dumps(data).encode())
    data = record() | {"signal_name": "camera_quality", "unit": "ratio", "signal_value": 1.1}
    with pytest.raises(ValueError):
        normalize(json.dumps(data).encode())


def test_mission_reversed_time() -> None:
    data = {
        "mission_id": record()["mission_id"],
        "robot_id": record()["robot_id"],
        "started_at": "2026-12-02T12:00:00Z",
        "ended_at": "2026-12-01T12:00:00Z",
    }
    with pytest.raises(ValueError):
        Mission.model_validate_json(json.dumps(data))


def test_control_characters_rejected_before_database_write() -> None:
    for field in ("city", "software_version"):
        data = record() | {field: "value\x00suffix"}
        with pytest.raises(ValueError):
            normalize(json.dumps(data).encode())
