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
        subprocess.run(
            [uv, "pip", "install", "--offline", "--python", str(python), str(wheels[0])],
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
                "from importlib.metadata import version; "
                "assert fleet_intelligence.__version__ == version('fleet-intelligence'); "
                "print('PASS: isolated wheel imports and distribution metadata')",
            ],
            cwd=directory,
            check=True,
        )


if __name__ == "__main__":
    main()
