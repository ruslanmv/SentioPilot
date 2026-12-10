"""OllaBridge device pairing; credentials never appear in research outputs."""
import json
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

SERVER = "https://app.ollabridge.com"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def normalize_base(server):
    u = urlparse(server.rstrip("/"))
    if not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError("Invalid OllaBridge server URL")
    if not (u.scheme == "https" or (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1"))):
        raise ValueError("Use HTTPS or loopback HTTP")
    if u.path not in ("", "/v1"):
        raise ValueError("Use the server root or /v1")
    return f"{u.scheme}://{u.netloc}/v1"

def pair(code, server=SERVER):
    base = normalize_base(server)
    clean = re.sub(r"[ -]", "", code.strip()).upper()
    if not re.fullmatch(r"[A-Z0-9]{8}", clean):
        raise ValueError("Enter the eight-character code shown by OllaBridge")
    request = Request(base.removesuffix("/v1") + "/pair",
        data=json.dumps({"code": clean, "label": "SentioPilot"}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "SentioPilot/0.2"}, method="POST")
    try:
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            result = json.load(response)
    except (HTTPError, URLError, TimeoutError, ValueError):
        raise RuntimeError("Cannot reach OllaBridge pairing endpoint; check the server and use a fresh code") from None
    if not result.get("ok") or not isinstance(result.get("token"), str) or not result["token"]:
        raise RuntimeError("Pairing rejected. Sign in, verify the code is unused and unexpired, and try again.")
    return base, result["token"]

def token_path():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"sentiopilot"/"ollabridge.json"

def save_token(base, token):
    path = token_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".pair-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"base": base, "token": token}, f)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def load_token(base):
    try:
        data = json.loads(token_path().read_text(encoding="utf-8"))
        if data.get("base") == base and isinstance(data.get("token"), str):
            return data["token"]
    except (OSError, ValueError, AttributeError):
        pass
    return ""

def forget_token():
    token_path().unlink(missing_ok=True)
