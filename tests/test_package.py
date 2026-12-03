"""Check the installed package rather than a sys.path override."""

import importlib
from importlib.metadata import version
from pathlib import Path

import pytest

import fleet_intelligence


def test_installed_distribution_version() -> None:
    assert fleet_intelligence.__version__ == version("fleet-intelligence")


@pytest.mark.parametrize(
    "component",
    ["backend", "intelligence", "intelligence.providers", "simulations", "evaluation"],
)
def test_component_imports(component: str) -> None:
    module = importlib.import_module(f"fleet_intelligence.{component}")
    assert module.__name__ == f"fleet_intelligence.{component}"


def test_pep561_marker() -> None:
    assert fleet_intelligence.__file__ is not None
    assert Path(fleet_intelligence.__file__).with_name("py.typed").is_file()
