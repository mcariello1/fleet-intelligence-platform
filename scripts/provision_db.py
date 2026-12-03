"""Provision a NEW dedicated cluster. Writes secrets only to a private ignored file."""

import argparse
import json
import os
import secrets
from dataclasses import asdict
from pathlib import Path

from fleet_intelligence.storage.provision import provision


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path(".cache/database-access.json"))
    parser.add_argument("--runtime-host")
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("output_exists_use_existing_credentials")
    passwords = {
        role: secrets.token_urlsafe(32)
        for role in ("fleet_ingest", "fleet_intelligence", "fleet_scorer")
    }
    access = provision(os.environ["FLEET_ADMIN_DSN"], passwords, runtime_host=args.runtime_host)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as file:
        json.dump(asdict(access), file)
    print("Database roles and migrations ready; private access file written.")


if __name__ == "__main__":
    main()
