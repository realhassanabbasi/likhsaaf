"""Test a built LikhSaaf wheel away from the source directory, offline."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import venv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    wheel = parser.parse_args().wheel.resolve(strict=True)
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        venv.create(str(root / "venv"), with_pip=True)
        bindir = root / "venv" / ("Scripts" if os.name == "nt" else "bin")
        python = bindir / ("python.exe" if os.name == "nt" else "python")
        cli = bindir / ("likhsaaf.exe" if os.name == "nt" else "likhsaaf")

        def run(*args):
            return subprocess.check_output(args, cwd=str(root), env=env, text=True)

        print(run(python, "-Im", "pip", "install", "--no-index", "--no-deps", str(wheel)))
        print(run(python, "-I", "-c", "import likhsaaf; print(likhsaaf.__file__)"))
        print(run(cli, "bench"))
        print(run(python, "-Im", "likhsaaf.cli", "bench"))
        # A broken relative fixture should only affect an explicit override.
        (root / "data").mkdir()
        (root / "data" / "intents.jsonl").write_text("{}", encoding="utf-8")
        print(run(cli, "bench"))
        if subprocess.call([cli, "bench", "--data", "data/intents.jsonl"],
                           cwd=str(root), env=env) != 2:
            raise RuntimeError("the explicit data override was ignored")


if __name__ == "__main__":
    main()
