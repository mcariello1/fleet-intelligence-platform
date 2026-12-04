"""Install the built wheel in an isolated environment outside the repository."""

import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv must be on PATH")
    wheels = list((root / "dist").glob("*.whl"))
    if len(wheels) != 1:
        raise SystemExit("Expected exactly one wheel in dist/")
    with ZipFile(wheels[0]) as archive:
        for name in archive.namelist():
            if not name.startswith(("fleet_intelligence/", "fleet_intelligence-")):
                raise SystemExit(f"Unexpected wheel entry: {name}")
    with tempfile.TemporaryDirectory(prefix="fleet-wheel-") as temporary:
        directory = Path(temporary)
        environment = directory / "venv"
        subprocess.run([uv, "venv", "--python", "3.12.16", str(environment)], check=True)
        python = environment / "bin/python"
        requirements = directory / "runtime-requirements.txt"
        subprocess.run(
            [
                uv,
                "export",
                "--locked",
                "--no-dev",
                "--no-emit-project",
                "--format",
                "requirements-txt",
                "--output-file",
                str(requirements),
            ],
            cwd=root,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        subprocess.run(
            [uv, "pip", "sync", "--require-hashes", "--python", str(python), str(requirements)],
            check=True,
        )
        subprocess.run(
            [
                uv,
                "pip",
                "install",
                "--offline",
                "--no-deps",
                "--python",
                str(python),
                str(wheels[0]),
            ],
            check=True,
        )
        subprocess.run(
            [
                str(python),
                "-I",
                "-c",
                "import fleet_intelligence; "
                "import fleet_intelligence.backend; "
                "import fleet_intelligence.intelligence.providers; "
                "import fleet_intelligence.simulations; "
                "import fleet_intelligence.evaluation; "
                "import fleet_intelligence.storage.postgres; "
                "from fleet_intelligence.contracts.events import Event; "
                "from importlib.resources import files; "
                "assert Event.model_json_schema()['additionalProperties'] is False; "
                "assert files('fleet_intelligence.storage').joinpath("
                "'migrations/001_telemetry.sql').is_file(); "
                "from importlib.metadata import version; "
                "assert fleet_intelligence.__version__ == version('fleet-intelligence'); "
                "print('PASS: isolated wheel imports and distribution metadata')",
            ],
            cwd=directory,
            check=True,
        )


if __name__ == "__main__":
    main()
