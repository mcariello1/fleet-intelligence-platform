"""Explicit local synthetic-file ingestion. No provider credentials or SDKs."""

import argparse
import json
import logging
import os
from pathlib import Path
from uuid import UUID

from fleet_intelligence.ingestion.config import IngestionConfig
from fleet_intelligence.ingestion.service import IngestionService
from fleet_intelligence.ingestion.sources import JsonlSource
from fleet_intelligence.storage.postgres import PostgresStore


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--source-id", type=UUID, required=True)
    parser.add_argument(
        "--stream-id",
        type=UUID,
        required=True,
        help="Reuse to resume; use a new UUID for historical replay",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        config = IngestionConfig.from_environment(os.environ)
        with JsonlSource(args.path, args.source_id, args.stream_id, config.batch_size) as source:
            report = IngestionService(
                PostgresStore(config.database_dsn.get_secret_value()),
                attempts=config.retry_attempts,
            ).run(source)
        print(json.dumps(report.summary()))
        return 0 if report.status == "complete" else 1
    except (ValueError, OSError):
        print(json.dumps({"status": "failed", "error_code": "configuration_or_source_invalid"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
