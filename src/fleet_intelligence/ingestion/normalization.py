"""Explicit, versioned source-unit conversion before strict contract validation."""

import json
import math
from typing import Any

from fleet_intelligence.contracts.events import Event

NORMALIZATION_VERSION = "1.0"
CONVERSIONS = {
    ("speed", "km/h"): ("m/s", 1 / 3.6),
    ("network_latency", "s"): ("ms", 1000.0),
    ("localization_error", "cm"): ("m", 0.01),
    ("camera_quality", "%"): ("ratio", 0.01),
}


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def normalize(payload: bytes) -> Event:
    value = json.loads(payload, object_pairs_hook=unique_object)
    if not isinstance(value, dict):
        raise ValueError("object_required")
    signal, unit = value.get("signal_name"), value.get("unit")
    if not isinstance(signal, str) or not isinstance(unit, str):
        raise ValueError("signal_unit_required")
    conversion = CONVERSIONS.get((signal, unit))
    if conversion:
        canonical, factor = conversion
        number = value.get("signal_value")
        if number is not None:
            if isinstance(number, bool) or not isinstance(number, (float, int)):
                raise ValueError("numeric_signal_required")
            if not math.isfinite(number):
                raise ValueError("finite_signal_required")
            value["signal_value"] = number * factor
        value["unit"] = canonical
    # JSON mode accepts UUID/ISO representations while preserving strict scalar types.
    return Event.model_validate_json(json.dumps(value))
