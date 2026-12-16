"""Stage a standalone Docker Space directory from the current source checkout."""
import argparse
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
HF=ROOT/"hf"

def prepare(destination, *, public_demo=False):
    destination=Path(destination).resolve()
    if destination==ROOT or ROOT.is_relative_to(destination) or destination.is_relative_to(ROOT/"src") or destination.is_relative_to(ROOT/"web") or destination.is_relative_to(HF):
        raise ValueError("Choose a separate staging directory (e.g. /tmp/sentiopilot-space)")
    destination.mkdir(parents=True,exist_ok=True)
    if any(p.name!=".git" for p in destination.iterdir()):
        raise ValueError("Staging directory must be empty except for .git")
    for name in ("pyproject.toml","LICENSE","CITATION.cff"):
        shutil.copy2(ROOT/name,destination/name)
    # Only tracked application files; exclude untracked secrets, local runs and caches.
    tracked=subprocess.check_output(["git","-C",str(ROOT),"ls-files","-z","--","src/","web/"]).decode().split("\0")
    for name in filter(None,tracked):
        rel=Path(name)
        if any(part in {"node_modules","dist","results","data","__pycache__",".git"} or part.startswith(".env") for part in rel.parts):
            continue
        source=ROOT/rel
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"Tracked source is missing or a symlink: {rel}")
        target=destination/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,target)
    for name in ("Dockerfile","README.md","hf_start.py",".dockerignore",".gitignore","DEPLOYMENT.md"):
        shutil.copy2(HF/name,destination/name)
    # The generated marker is part of the image, not a mutable Space variable.
    (destination/"deployment-mode.txt").write_text(
        "public-demo\n" if public_demo else "private-production\n", encoding="utf-8")
    if public_demo:
        readme = destination / "README.md"
        text = readme.read_text(encoding="utf-8").split("\n---\n", 1)[0]
        readme.write_text(text + "\n---\n\n# SentioPilot — demonstration\n\nOpen the App tab to explore a synthetic example. This separate public image cannot access real conversations or cloud AI.\n", encoding="utf-8")
    print(destination)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True)
    parser.add_argument("--public-demo",action="store_true",help="Lock the image to synthetic-only public mode")
    args=parser.parse_args()
    prepare(args.output, public_demo=args.public_demo)
