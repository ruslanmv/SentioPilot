"""Build the React studio; shared by source installation and release packaging."""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_frontend():
    node = shutil.which("node")
    npm = shutil.which("npm")
    if not node or not npm:
        raise RuntimeError("Install Node.js 22+ with npm, or use a packaged release wheel.")
    version = subprocess.check_output([node, "--version"], text=True).strip()
    if int(version.lstrip("v").split(".")[0]) < 22:
        raise RuntimeError("Node.js 22+ is required for a source build.")
    web = ROOT / "web"
    install = "ci" if (web / "package-lock.json").is_file() else "install"
    subprocess.run([npm, install, "--no-audit", "--no-fund"], cwd=web, check=True)
    subprocess.run([npm, "run", "build"], cwd=web, check=True)
    dist = web / "dist"
    if not (dist / "index.html").is_file():
        raise RuntimeError("React build did not produce an index.html.")
    return dist
