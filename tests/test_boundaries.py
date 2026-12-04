"""Exercise both rejection and permitted dependency directions."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest


def load_guard() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / "scripts/check_boundaries.py"
    spec = importlib.util.spec_from_file_location("check_boundaries", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "source",
    [
        "import fleet_intelligence.evaluation",
        "from fleet_intelligence.simulations import truth",
        "from fleet_intelligence import evaluation",
        "from ..evaluation import truth",
        "from .. import simulations",
    ],
)
def test_rejects_truth_dependencies(source: str) -> None:
    assert load_guard().forbidden_imports(source, "fleet_intelligence.intelligence")


def test_allows_neutral_dependencies() -> None:
    assert not load_guard().forbidden_imports(
        "from typing import Protocol", "fleet_intelligence.intelligence"
    )


def test_intelligence_dependency_boundary() -> None:
    assert not load_guard().check_tree(Path(__file__).resolve().parents[1] / "src")


@pytest.mark.parametrize(
    "package,source",
    [
        ("fleet_intelligence.contracts", "from fleet_intelligence.ingestion import service"),
        ("fleet_intelligence.ingestion", "from fleet_intelligence.evaluation import truth"),
        ("fleet_intelligence.storage", "import fleet_intelligence.simulations"),
        ("fleet_intelligence.intelligence", "from fleet_intelligence.storage import provision"),
        ("fleet_intelligence.intelligence", "from fleet_intelligence.storage import postgres"),
    ],
)
def test_extended_component_boundaries(package: str, source: str) -> None:
    assert load_guard().forbidden_imports(source, package)
