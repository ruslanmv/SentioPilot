"""Build a self-contained wheel with the compiled React studio included."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from build_frontend import ROOT, build_frontend


def main():
    dist = build_frontend()
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    # Stage only package inputs; do not commit generated frontend files.
    with tempfile.TemporaryDirectory(prefix="sentiopilot-build-") as tmp:
        stage = Path(tmp)
        for name in ("pyproject.toml", "README.md", "LICENSE"):
            shutil.copy2(ROOT / name, stage / name)
        shutil.copytree(ROOT / "src", stage / "src",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info", "web_dist"))
        shutil.copytree(dist, stage / "src" / "sentiopilot" / "web_dist")
        subprocess.run([sys.executable, "-m", "build", "--wheel", "--outdir",
                        str(output), str(stage)], check=True)


if __name__ == "__main__":
    main()
