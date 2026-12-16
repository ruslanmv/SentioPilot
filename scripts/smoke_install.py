"""Verify the installed wheel and real local API from outside the source checkout."""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import Request, urlopen


def main():
    command = shutil.which("sentiopilot")
    if not command:
        raise RuntimeError("Installed sentiopilot command is missing.")
    subprocess.run([command, "--version"], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        env = dict(os.environ, SENTIO_RESULTS=str(Path(tmp) / "results"))
        env.pop("SENTIO_WEB_DIST", None)
        with (Path(tmp) / "server.log").open("w+", encoding="utf-8") as log:
            process = subprocess.Popen([command, "web", "--no-browser", "--port", str(port)],
                                       cwd=tmp, env=env, stdout=log, stderr=subprocess.STDOUT)
            def fetch(path, body=None):
                req = Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                              headers={"Content-Type": "application/json", "X-SentioPilot": "local"})
                with urlopen(req, timeout=5) as response:
                    return response.read()
            try:
                for _ in range(120):
                    if process.poll() is not None:
                        raise RuntimeError("Studio exited before startup.")
                    try:
                        if json.loads(fetch("/api/health"))["status"] == "ok":
                            break
                    except OSError:
                        time.sleep(.5)
                else:
                    raise RuntimeError("Studio did not start.")
                html = fetch("/").decode()
                assert "SentioPilot" in html
                asset = re.search(r'<script[^>]+src="(/assets/[^"]+\.js)"', html)
                assert asset, "Compiled JS is missing from index.html"
                js = fetch(asset.group(1))
                assert js and not js.lstrip().startswith(b"<!doctype"), "JS asset did not load"
                rid = json.loads(fetch("/api/runs", {"demo": True}))["id"]
                for _ in range(180):
                    status = json.loads(fetch("/api/runs/" + rid))
                    if status["status"] == "complete":
                        break
                    if status["status"] == "error":
                        raise RuntimeError(status["detail"])
                    time.sleep(.5)
                else:
                    raise RuntimeError("Demo timed out.")
                report = json.loads(fetch("/api/runs/" + rid + "/report"))
                assert report["meta"]["demo"] and report["research"]["total"] == 18
                assert len(report["extended"]["chapters"]) == 12
                print("Installed studio, JS assets and offline demo verified.")
            except Exception:
                log.seek(0)
                print(log.read(), file=sys.stderr)
                raise
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    main()
