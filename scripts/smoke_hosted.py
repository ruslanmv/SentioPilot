"""Smoke test a running studio, tolerating connection resets during startup."""
import argparse
import http.client
import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def request(base, path, body=None, timeout=5):
    req = Request(base.rstrip("/") + path,
                  data=json.dumps(body).encode() if body is not None else None,
                  headers={"Content-Type": "application/json", "X-SentioPilot": "local"})
    with urlopen(req, timeout=timeout) as response:
        return response.read()


def wait_ready(base, timeout=90, interval=1):
    """Retry both refused and reset connections, with a bounded deadline."""
    deadline = time.monotonic() + timeout
    last = "no response"
    while time.monotonic() < deadline:
        try:
            if json.loads(request(base, "/api/health",
                                  timeout=min(5, max(.1, deadline-time.monotonic())))) == {"status": "ok"}:
                print("Studio health endpoint is ready.", flush=True)
                return
            last = "unexpected health response"
        except (URLError, OSError, http.client.HTTPException, ValueError) as exc:
            last = str(exc)
        time.sleep(min(interval, max(0, deadline-time.monotonic())))
    raise RuntimeError(f"Studio not ready after {timeout}s: {last}")


def expect_forbidden(base, path, body=None):
    try:
        request(base, path, body)
    except HTTPError as exc:
        if exc.code == 403:
            return
        raise
    raise AssertionError(f"Public demo unexpectedly allowed {path}")


def verify_demo(base):
    bootstrap = json.loads(request(base, "/api/bootstrap"))
    assert bootstrap == {"mode": "demo", "requires_access_key": False}, bootstrap
    html = request(base, "/").decode()
    assert "SentioPilot" in html
    asset = re.search(r'<script[^>]+src="(/assets/[^"]+\.js)"', html)
    assert asset, "Compiled JS missing"
    js = request(base, asset.group(1))
    assert js and not js.lstrip().lower().startswith(b"<!doctype"), "JS asset did not load"
    expect_forbidden(base, "/api/runs", {"url": "481aTyNjJwM"})
    expect_forbidden(base, "/api/pair", {"code": "test"})
    expect_forbidden(base, "/api/models")
    expect_forbidden(base, "/api/channel/connect", {})
    rid = json.loads(request(base, "/api/runs", {"demo": True}))["id"]
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        state = json.loads(request(base, "/api/runs/" + rid))
        if state["status"] == "complete":
            break
        if state["status"] == "error":
            raise RuntimeError(state["detail"])
        time.sleep(.5)
    else:
        raise RuntimeError("Hosted offline demo timed out")
    report = json.loads(request(base, "/api/runs/" + rid + "/report"))
    assert report["meta"]["demo"] is True
    assert report["research"]["total"] == 18
    assert len(report["extended"]["chapters"]) == 12
    assert json.loads(request(base, "/api/runs", {"demo": True}))["id"] == rid
    assert request(base, "/api/runs/" + rid + "/download")
    print("Hosted demo, static assets, access restrictions, report and reuse verified.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--ready-only", action="store_true")
    args = parser.parse_args()
    wait_ready(args.base_url)
    if not args.ready_only:
        verify_demo(args.base_url)


if __name__ == "__main__":
    main()
