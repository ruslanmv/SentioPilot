"""Install from a source checkout into .venv and launch the research studio."""
import argparse
import os
import subprocess
import sys
import venv
from build_frontend import ROOT, build_frontend


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-launch", action="store_true", help="Install without starting the studio")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Python 3.11 or newer is required.")
    try:
        build_frontend()
        env = ROOT / ".venv"
        python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if not python.is_file():
            venv.EnvBuilder(with_pip=True).create(env)
        subprocess.run([str(python), "-m", "pip", "install", "-e", str(ROOT)], check=True)
        print("SentioPilot installed in .venv.", flush=True)
        if not args.no_launch:
            return subprocess.call([str(python), "-m", "sentiopilot.cli"], cwd=ROOT)
        return 0
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Installation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
