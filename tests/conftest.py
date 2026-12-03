"""Integration is explicit and must not silently skip missing database setup."""

import json
import os
from pathlib import Path

import pytest

from fleet_intelligence.storage.provision import DatabaseAccess


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--integration", action="store_true", help="Require real PostgreSQL tests")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if not config.getoption("--integration"):
        for item in items:
            if "integration" in item.keywords:
                item.add_marker(pytest.mark.skip(reason="run with --integration and PostgreSQL"))


@pytest.fixture(scope="session")
def access() -> DatabaseAccess:
    path = os.environ.get("FLEET_TEST_ACCESS_FILE")
    if not path:
        pytest.fail("FLEET_TEST_ACCESS_FILE is required with --integration")
    return DatabaseAccess(**json.loads(Path(path).read_text()))
