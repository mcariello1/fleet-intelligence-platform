"""Check preserved baseline and complete requirement/backlog traceability."""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    expected = (ROOT / "config/requirements-v1.0.sha256").read_text().split()[0]
    actual = hashlib.sha256((ROOT / "config/REQUIREMENTS.md").read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit("Requirements v1.0 changed")
    trace = (ROOT / "docs/TRACEABILITY.md").read_text()
    amendment = (ROOT / "config/REQUIREMENTS_v1.1.md").read_text()
    roadmap = (ROOT / "docs/ROADMAP.md").read_text()
    for prefix, count in (("FR", 12), ("NFR", 6), ("LLM", 3), ("EVAL", 7)):
        for number in range(1, count + 1):
            requirement = f"{prefix}-{number:0{3 if prefix in ('LLM', 'EVAL') else 2}d}"
            if f"| {requirement} |" not in trace:
                raise SystemExit(f"Missing traceability: {requirement}")
            if prefix in ("LLM", "EVAL") and f"| {requirement} |" not in amendment:
                raise SystemExit(f"Missing acceptance criteria: {requirement}")
    for issue in set(re.findall(r"FFI-\d{3}", trace)):
        if f"| {issue} |" not in roadmap:
            raise SystemExit(f"Missing backlog issue: {issue}")
    print("PASS: original baseline hash, 28 traceability rows, 10 amended requirements")


if __name__ == "__main__":
    main()
