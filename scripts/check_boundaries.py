"""Static import guard; runtime truth isolation requires separate access tests."""

import ast
from pathlib import Path

FORBIDDEN = ("fleet_intelligence.simulations", "fleet_intelligence.evaluation")


def forbidden_imports(source: str, package: str) -> list[str]:
    blocked_modules: tuple[str, ...] = FORBIDDEN
    component = package.split(".")[1] if "." in package else ""
    if component == "contracts":
        blocked_modules += tuple(
            "fleet_intelligence." + name
            for name in ("backend", "ingestion", "storage", "intelligence")
        )
    elif component in {"ingestion", "storage"}:
        blocked_modules += ("fleet_intelligence.intelligence", "fleet_intelligence.backend")
    elif component == "intelligence":
        blocked_modules += (
            "fleet_intelligence.ingestion",
            "fleet_intelligence.storage.provision",
            "fleet_intelligence.storage.migrate",
            "fleet_intelligence.storage.postgres",
        )
    violations: list[str] = []
    for node in ast.walk(ast.parse(source)):
        modules: list[str] = []
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parents = package.split(".")
                base = ".".join(parents[: len(parents) - node.level + 1] + ([base] if base else []))
            modules = [base, *(f"{base}.{alias.name}" for alias in node.names)]
        for module in modules:
            if any(
                module == blocked or module.startswith(blocked + ".") for blocked in blocked_modules
            ):
                violations.append(module)
    return violations


def check_tree(root: Path) -> list[str]:
    violations: list[str] = []
    for path in sorted((root / "fleet_intelligence").rglob("*.py")):
        package = ".".join(path.relative_to(root).parent.parts)
        if package.split(".")[1:2] not in [
            ["intelligence"],
            ["contracts"],
            ["ingestion"],
            ["storage"],
        ]:
            continue
        violations.extend(
            f"{path}: {name}" for name in forbidden_imports(path.read_text(), package)
        )
    return violations


def main() -> None:
    violations = check_tree(Path(__file__).resolve().parents[1] / "src")
    if violations:
        raise SystemExit("Forbidden component imports:\n" + "\n".join(violations))
    print("PASS: neutral contracts and ingestion/intelligence dependency boundaries")


if __name__ == "__main__":
    main()
