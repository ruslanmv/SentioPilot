import os
import tempfile
import unittest
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch, Mock
from fastapi.testclient import TestClient
from sentiopilot.channel import ChannelSession, SCOPES
from sentiopilot.web_api import create_app

class ChannelTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ, {"SENTIO_GOOGLE_CLIENT_ID":"test-id",
                                       "SENTIO_GOOGLE_CLIENT_SECRET":"test-secret"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_pkce_state_and_single_use(self):
        session=ChannelSession()
        url,state=session.begin(8765)
        query=parse_qs(urlparse(url).query)
        self.assertEqual(query["code_challenge_method"],["S256"])
        self.assertEqual(set(query["scope"][0].split()),set(SCOPES))
        with patch("sentiopilot.channel.google_json",return_value={
                "access_token":"fake-token","expires_in":3600,"scope":" ".join(SCOPES)}) as exchange:
            with self.assertRaises(ValueError):
                session.finish(state,"wrong-cookie","code")
            exchange.assert_not_called()
            session.finish(state,state,"code")
            self.assertTrue(session.connected())
            self.assertEqual(session.access_token(),"fake-token")
            with self.assertRaises(ValueError):
                session.finish(state,state,"code")

    def test_owner_video_rejects_other_channel(self):
        session=ChannelSession()
        client=Mock()
        client.get.side_effect=[{"items":[{"id":"mine"}]},
                                {"items":[{"snippet":{"channelId":"other"}}]}]
        with patch.object(session,"client",return_value=client):
            with self.assertRaises(ValueError):
                session.owned_video("abcdefghijk")

    def test_callback_and_hosted_denial(self):
        with tempfile.TemporaryDirectory() as d:
            client=TestClient(create_app(root=d),base_url="http://127.0.0.1:8765")
            self.assertEqual(client.get("/api/channel/status").json(),{"available":True,"connected":False})
            h={"X-SentioPilot":"local"}
            self.assertEqual(client.post("/api/channel/connect",json={}).status_code,403)
            start=client.post("/api/channel/connect",json={},headers=h)
            self.assertEqual(start.status_code,200)
            state=parse_qs(urlparse(start.json()["url"]).query)["state"][0]
            with patch("sentiopilot.channel.google_json",return_value={"access_token":"token",
                    "expires_in":3600,"scope":" ".join(SCOPES)}):
                callback=client.get("/oauth/youtube/callback",params={"state":state,"code":"code"},
                                    follow_redirects=False)
                self.assertEqual(callback.status_code,303)
                self.assertEqual(callback.headers["location"],"/?channel=connected")
            self.assertTrue(client.get("/api/channel/status").json()["connected"])
            hosted=TestClient(create_app(root=d,hosted_mode="demo"))
            self.assertFalse(hosted.get("/api/channel/status").json()["available"])
            self.assertEqual(hosted.post("/api/channel/connect",json={},headers=h).status_code,403)

    def test_owner_run_requires_permissions(self):
        with tempfile.TemporaryDirectory() as d:
            client=TestClient(create_app(root=d))
            h={"X-SentioPilot":"local"}
            r=client.post("/api/runs",json={"owner_video":True,"url":"abcdefghijk"},headers=h)
            self.assertEqual(r.status_code,400)
            r=client.post("/api/runs",json={"owner_video":True,"url":"abcdefghijk","policy_reviewed":True},headers=h)
            self.assertEqual(r.status_code,400)
