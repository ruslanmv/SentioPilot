"""Official YouTube API collector; no scraping or account profiling."""
import json
import re
import time
from urllib.parse import urlparse, parse_qs, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .storage import now, write_json, write_jsonl

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")


def video_id(value):
    if VIDEO_ID.fullmatch(value):
        return value
    u = urlparse(value)
    if u.scheme not in ("https", "http"):
        raise ValueError("Provide a YouTube URL or 11-character video ID")
    host = u.hostname or ""
    parts = u.path.strip("/").split("/")
    candidate = ""
    if host == "youtu.be":
        candidate = parts[0]
    elif host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
        if u.path == "/watch":
            candidate = parse_qs(u.query).get("v", [""])[0]
        elif len(parts) == 2 and parts[0] in {"shorts", "live", "embed"}:
            candidate = parts[1]
    if not VIDEO_ID.fullmatch(candidate):
        raise ValueError("Invalid YouTube video URL or ID")
    return candidate


class APIError(RuntimeError):
    pass


class YouTubeClient:
    def __init__(self, key=None, *, access_token=None):
        if not key and not access_token:
            raise ValueError("Set YOUTUBE_API_KEY or connect your channel")
        self.key = key
        self.access_token = access_token
        self.requests = 0

    def get(self, endpoint, **params):
        if self.key and not self.access_token:
            params["key"] = self.key
        url = "https://www.googleapis.com/youtube/v3/" + endpoint + "?" + urlencode(params)
        request = Request(url, headers={"Authorization": "Bearer " + self.access_token}) if self.access_token else url
        for attempt in range(4):
            self.requests += 1
            try:
                with urlopen(request, timeout=30) as response:
                    return json.load(response)
            except HTTPError as exc:
                try:
                    reason = json.loads(exc.read())["error"]["errors"][0]["reason"]
                except (ValueError, KeyError, IndexError, TypeError):
                    reason = "unknown"
                retry = exc.code in (429, 500, 502, 503, 504) or reason in ("rateLimitExceeded", "userRateLimitExceeded")
                if not retry or attempt == 3:
                    raise APIError(f"YouTube API HTTP {exc.code}: {reason}") from None
            except (URLError, TimeoutError):
                if attempt == 3:
                    raise APIError("YouTube network request failed") from None
            time.sleep(2 ** attempt)

    def pages(self, endpoint, **params):
        tokens = set()
        while True:
            page = self.get(endpoint, **params)
            yield from page.get("items", [])
            token = page.get("nextPageToken")
            if not token:
                return
            if token in tokens:
                raise APIError("Repeated pagination token")
            tokens.add(token)
            params["pageToken"] = token


def collect(client, url, output, max_comments=None, include_replies=True, progress=None):
    from pathlib import Path
    vid = video_id(url)
    if max_comments is not None and max_comments < 1:
        raise ValueError("max-comments must be positive")
    output = Path(output)
    if (output / "comments.jsonl").exists():
        raise ValueError("Output already contains comments; choose a fresh directory")
    rows, seen, warnings = [], set(), []
    stamp = now()
    complete = True
    limited = False

    def add(item, parent=None):
        s = item["snippet"]
        cid = item["id"]
        if cid not in seen:
            seen.add(cid)
            rows.append({"id": cid, "video_id": vid, "parent_id": parent,
                         "text": s.get("textOriginal", s.get("textDisplay", "")),
                         "likes": s.get("likeCount", 0), "published_at": s.get("publishedAt"),
                         "collected_at": stamp, "source": "youtube_api"})
            if progress and (len(rows) == 1 or len(rows) % 25 == 0):
                progress(len(rows))
        return max_comments is not None and len(rows) >= max_comments

    try:
        for thread in client.pages("commentThreads", part="snippet", videoId=vid,
                                   maxResults=100, textFormat="plainText", order="time"):
            top = thread["snippet"]["topLevelComment"]
            if add(top):
                limited = True
                break
            if include_replies and thread["snippet"].get("totalReplyCount", 0):
                reply_count = 0
                try:
                    for reply in client.pages("comments", part="snippet", parentId=top["id"],
                                              maxResults=100, textFormat="plainText"):
                        reply_count += 1
                        if add(reply, top["id"]):
                            limited = True
                            break
                    if not limited and reply_count < thread["snippet"]["totalReplyCount"]:
                        warnings.append("At least one thread had fewer accessible replies than advertised.")
                        complete = False
                except APIError as exc:
                    warnings.append(str(exc))
                    complete = False
                    if "quotaExceeded" in str(exc):
                        break
            if limited:
                break
    except APIError as exc:
        complete = False
        warnings.append(str(exc))
    if limited:
        warnings.append("Collection stopped at user-specified record limit.")
    if not include_replies:
        warnings.append("Replies excluded by configuration.")
    manifest = {"video_id": vid, "source": "youtube_api", "collected_at": stamp,
                "records": len(rows), "top_level": sum(r["parent_id"] is None for r in rows),
                "replies": sum(r["parent_id"] is not None for r in rows),
                "completed_requested_traversal": complete and not limited,
                "include_replies": include_replies, "requests": client.requests,
                "warnings": list(dict.fromkeys(warnings))}
    write_jsonl(output / "comments.jsonl", rows)
    write_json(output / "collection.json", manifest)
    if progress:
        progress(len(rows))
    return manifest
