"""Export neutral JSON schemas; --check detects unreviewed contract drift."""

import argparse
import json
from pathlib import Path

from fleet_intelligence.contracts.events import Event, Mission


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "config/schemas"
    for name, contract in (("event-v1", Event), ("mission-v1", Mission)):
        path = root / f"{name}.json"
        content = json.dumps(contract.model_json_schema(), indent=2, sort_keys=True) + "\n"
        if args.check:
            if not path.exists() or path.read_text() != content:
                raise SystemExit(f"Schema drift: {name}")
        else:
            root.mkdir(parents=True, exist_ok=True)
            path.write_text(content)


if __name__ == "__main__":
    main()
