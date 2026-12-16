"""Optional local-only Google desktop OAuth and read-only YouTube channel access."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from datetime import date, timedelta
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError
from .youtube import YouTubeClient

SCOPES = (
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
)
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"


def google_json(url, *, form=None, token=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if form is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        data = urlencode(form).encode()
    try:
        with urlopen(Request(url, data=data, headers=headers), timeout=30) as response:
            return json.load(response)
    except (OSError, URLError, ValueError):
        raise RuntimeError("Google request failed. Check authorization, enabled APIs and quota.") from None


class ChannelSession:
    """One local user; no refresh tokens or access tokens written to disk."""
    def __init__(self):
        self.client_id = os.getenv("SENTIO_GOOGLE_CLIENT_ID", "").strip()
        self.client_secret = os.getenv("SENTIO_GOOGLE_CLIENT_SECRET", "").strip()
        self.lock = threading.RLock()
        self.pending = None
        self.token = ""
        self.expires = 0.0

    @property
    def configured(self):
        return bool(self.client_id and self.client_secret)

    def connected(self):
        with self.lock:
            if time.monotonic() >= self.expires:
                self.token = ""
            return bool(self.token)

    def begin(self, port):
        if not self.configured:
            raise ValueError("Google OAuth is not configured. See the My Channel setup guide.")
        if not 1 <= port <= 65535:
            raise ValueError("Invalid local port.")
        redirect = f"http://127.0.0.1:{port}/oauth/youtube/callback"
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        with self.lock:
            if self.connected():
                raise ValueError("Disconnect the current channel before connecting another.")
            self.pending = (state, verifier, redirect, time.monotonic() + 600)
        query = urlencode({"client_id": self.client_id, "redirect_uri": redirect,
                           "response_type": "code", "scope": " ".join(SCOPES),
                           "state": state, "code_challenge": challenge,
                           "code_challenge_method": "S256", "access_type": "online",
                           "prompt": "select_account"})
        return AUTH_URL + "?" + query, state

    def finish(self, state, cookie, code):
        with self.lock:
            pending = self.pending
            if (not pending or not state or not cookie or not code or
                    not hmac.compare_digest(state, pending[0]) or
                    not hmac.compare_digest(cookie, pending[0]) or time.monotonic() >= pending[3]):
                raise ValueError("Authorization expired or invalid. Start again.")
            self.pending = None
            result = google_json(TOKEN_URL, form={"code": code, "client_id": self.client_id,
                "client_secret": self.client_secret, "code_verifier": pending[1],
                "redirect_uri": pending[2], "grant_type": "authorization_code"})
            token = result.get("access_token")
            if not isinstance(token, str) or not token or not set(SCOPES).issubset(result.get("scope", "").split()):
                raise ValueError("Both read-only YouTube permissions are required for My Channel.")
            self.expires = time.monotonic() + min(int(result.get("expires_in", 3600)), 3600)
            self.token = token

    def access_token(self):
        with self.lock:
            if not self.connected():
                raise ValueError("Connect your YouTube channel first.")
            return self.token

    def disconnect(self):
        with self.lock:
            token = self.token
            self.token, self.expires, self.pending = "", 0.0, None
        # Always clear local credentials, even when Google cannot be reached.
        if token:
            try:
                with urlopen(Request("https://oauth2.googleapis.com/revoke",
                        data=urlencode({"token": token}).encode(),
                        headers={"Content-Type": "application/x-www-form-urlencoded"}), timeout=10):
                    pass
            except OSError:
                return False
        return True

    def client(self):
        return YouTubeClient(access_token=self.access_token())

    def channel(self, client):
        items = client.get("channels", part="snippet,contentDetails,statistics", mine="true").get("items", [])
        if len(items) != 1:
            raise ValueError("Select an account with exactly one accessible YouTube channel.")
        return items[0]

    def owned_video(self, video):
        client = self.client()
        channel = self.channel(client)
        items = client.get("videos", part="snippet", id=video).get("items", [])
        if not items or items[0]["snippet"].get("channelId") != channel["id"]:
            raise ValueError("Choose a video from your connected channel.")
        return client

    def overview(self, page=""):
        client = self.client()
        channel = self.channel(client)
        snippet, stats = channel["snippet"], channel.get("statistics", {})
        uploads = channel["contentDetails"]["relatedPlaylists"]["uploads"]
        params = {"part": "snippet,contentDetails", "playlistId": uploads, "maxResults": 25}
        if page:
            params["pageToken"] = page
        result = client.get("playlistItems", **params)
        videos = [{"id": item["contentDetails"]["videoId"], "title": item["snippet"].get("title", "Untitled"),
                   "published_at": item["snippet"].get("publishedAt")}
                  for item in result.get("items", []) if item.get("contentDetails", {}).get("videoId")]
        response = {"title": snippet.get("title", "My Channel"), "videos": videos,
                    "next_page": result.get("nextPageToken"), "lifetime_views": stats.get("viewCount"),
                    "subscribers": None if stats.get("hiddenSubscriberCount") else stats.get("subscriberCount"),
                    "video_count": stats.get("videoCount"), "analytics": None, "analytics_warning": ""}
        if not page:
            end = date.today() - timedelta(days=1)
            start = end - timedelta(days=27)
            query = urlencode({"ids":"channel==MINE", "startDate":start.isoformat(), "endDate":end.isoformat(),
                "metrics":"views,estimatedMinutesWatched,subscribersGained,subscribersLost"})
            try:
                report = google_json("https://youtubeanalytics.googleapis.com/v2/reports?" + query,
                                     token=self.access_token())
                rows = report.get("rows", [])
                if rows:
                    response["analytics"] = dict(zip([x["name"] for x in report["columnHeaders"]], rows[0]))
                    response["analytics"].update(start=start.isoformat(), end=end.isoformat())
                else:
                    response["analytics_warning"] = "No analytics available for the requested period."
            except (RuntimeError, ValueError, KeyError):
                response["analytics_warning"] = "Analytics unavailable; check the YouTube Analytics API and permissions."
        return response
