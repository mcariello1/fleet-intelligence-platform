"""Replicate a neutral fixture to measure ingestion only; this is not a simulator."""

import argparse
import hashlib
import json
import math
import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import UUID, uuid4, uuid5

import psycopg

from fleet_intelligence.ingestion.service import IngestionService
from fleet_intelligence.ingestion.sources import JsonlSource
from fleet_intelligence.storage.postgres import PostgresStore


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", type=int, default=100000)
    parser.add_argument("--output", type=Path, default=Path("artifacts/ingestion-benchmark.json"))
    args = parser.parse_args()
    if not 1 <= args.events <= 1000000:
        raise SystemExit("events must be between 1 and 1000000")
    fixture = Path(__file__).resolve().parents[1] / "tests/fixtures/events.jsonl"
    template = json.loads(fixture.read_bytes().splitlines()[0])
    namespace = UUID("240d2694-47b4-46ee-b5b9-dcb9a202187a")
    dsn = os.environ["FLEET_INGEST_DSN"]
    source_id = uuid4()  # Fresh identity prevents previous runs turning into duplicate benchmarks.
    store = PostgresStore(dsn)
    with tempfile.TemporaryDirectory(prefix="fleet-benchmark-") as directory:
        path = Path(directory) / "events.jsonl"
        with path.open("w") as file:
            for index in range(args.events):
                template["event_id"] = str(uuid5(namespace, str(index)))
                file.write(json.dumps(template, sort_keys=True, separators=(",", ":")) + "\n")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        started = time.perf_counter()
        with JsonlSource(path, source_id, uuid4()) as source:
            report = IngestionService(store).run(source)
        elapsed = time.perf_counter() - started
        replay_started = time.perf_counter()
        with JsonlSource(path, source_id, uuid4()) as source:
            replay = IngestionService(store).run(source)
        replay_elapsed = time.perf_counter() - replay_started
        if report.accepted != args.events or report.status != "complete":
            raise SystemExit("benchmark_ingestion_failed")
        if replay.duplicate != args.events or replay.status != "complete":
            raise SystemExit("benchmark_replay_failed")
        with psycopg.connect(dsn) as conn:
            row = conn.execute("SELECT version()").fetchone()
            assert row
            database_version = str(row[0])
            count = conn.execute(
                "SELECT count(*) FROM telemetry.events WHERE source_id=%s", (source_id,)
            ).fetchone()
            assert count == (args.events,)
        machine = platform.processor() or platform.machine()
        memory = "unavailable"
        if platform.system() == "Darwin":
            machine = subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], text=True
            ).strip()
            memory = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip()
        elif Path("/proc/meminfo").exists():
            memory = Path("/proc/meminfo").read_text().splitlines()[0]
        ordered = sorted(report.batch_seconds)
        result = {
            "scope": "ingestion_only",
            "events": args.events,
            "batch_size": 1000,
            "dataset_sha256": digest,
            "elapsed_seconds": elapsed,
            "events_per_second": args.events / elapsed,
            "batch_p50_seconds": ordered[math.ceil(len(ordered) * 0.5) - 1],
            "batch_p95_seconds": ordered[math.ceil(len(ordered) * 0.95) - 1],
            "replay_seconds": replay_elapsed,
            "replay_duplicates": replay.duplicate,
            "hardware": {
                "cpu": machine,
                "logical_cpus": os.cpu_count(),
                "memory": memory,
                "platform": platform.platform(),
                "python": platform.python_version(),
            },
            "database": database_version,
            "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "tracked_worktree_dirty": bool(
                subprocess.check_output(
                    ["git", "status", "--porcelain", "--untracked-files=no"], text=True
                ).strip()
            ),
            "limitations": [
                "Replicated fixture, not representative fleet diversity",
                "One local source, serial bounded batches; warm OS/database caches",
                "Excludes fixture generation and database/environment setup",
                "Includes file fingerprint, validation, raw capture and commits",
                "Does not measure NFR-06 end-to-end pipeline or external provider latency",
            ],
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
