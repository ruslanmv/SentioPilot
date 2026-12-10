"""Stage a standalone Docker Space directory from the current source checkout."""
import argparse
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
HF=ROOT/"hf"

def prepare(destination):
    destination=Path(destination).resolve()
    if destination==ROOT or ROOT.is_relative_to(destination) or destination.is_relative_to(ROOT/"src") or destination.is_relative_to(ROOT/"web") or destination.is_relative_to(HF):
        raise ValueError("Choose a separate staging directory (e.g. /tmp/sentiopilot-space)")
    destination.mkdir(parents=True,exist_ok=True)
    if any(p.name!=".git" for p in destination.iterdir()):
        raise ValueError("Staging directory must be empty except for .git")
    for name in ("pyproject.toml","LICENSE","CITATION.cff"):
        shutil.copy2(ROOT/name,destination/name)
    shutil.copytree(ROOT/"src",destination/"src",ignore=shutil.ignore_patterns("__pycache__","*.pyc","*.egg-info"))
    shutil.copytree(ROOT/"web",destination/"web",ignore=shutil.ignore_patterns("node_modules","dist",".env*",".git"))
    for name in ("Dockerfile","README.md","hf_start.py",".dockerignore",".gitignore","DEPLOYMENT.md"):
        shutil.copy2(HF/name,destination/name)
    print(destination)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    prepare(args.output)
