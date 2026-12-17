import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from urllib.parse import urlparse, parse_qs
from fastapi.testclient import TestClient
from sentiopilot.public_studio import create_public_app, COOKIE

HEADERS={"X-SentioPilot":"local"}
ENV={"OAUTH_CLIENT_ID":"test-client","SPACE_HOST":"test-studio.hf.space",
     "YOUTUBE_API_KEY":"owner-youtube-secret","OLLABRIDGE_API_KEY":"owner-cloud-secret"}

def fake_runner(output,**kwargs):
    assert kwargs["youtube_key"]=="personal-youtube"
    assert kwargs["max_comments"]==500
    p=Path(output)
    p.mkdir()
    (p/"studio.json").write_text(json.dumps({"demo":False,"video_id":"abcdefghijk"}))
    (p/"research.json").write_text("{}")
    (p/"extended_report.json").write_text("{}")
    (p/"extended_report.md").write_text("Personal report")

class PublicTests(unittest.TestCase):
    def sign_in(self,client,name):
        response=client.get("/auth/login",follow_redirects=False)
        self.assertEqual(response.status_code,307)
        query=parse_qs(urlparse(response.headers["location"]).query)
        self.assertEqual(query["scope"],["openid profile"])
        self.assertEqual(query["code_challenge_method"],["S256"])
        state=query["state"][0]
        with patch("sentiopilot.public_studio.provider_json",side_effect=[
            {"access_token":"hf-test"},{"sub":name,"preferred_username":name}]):
            response=client.get("/auth/callback",params={"state":state,"code":"code"},follow_redirects=False)
        self.assertEqual(response.headers["location"],"/")
        self.assertIn(COOKIE,client.cookies)
        self.assertEqual(client.get("/api/bootstrap").json()["username"],name)

    def test_isolation_and_signout(self):
        with patch.dict(os.environ,ENV), tempfile.TemporaryDirectory() as d:
            app=create_public_app(static=d,runner=fake_runner,secure_cookie=False)
            with TestClient(app) as a:
                b=TestClient(app)
                self.assertFalse(a.get("/api/bootstrap").json()["signed_in"])
                self.assertEqual(a.get("/api/history").status_code,401)
                self.assertEqual(a.post("/api/pair",headers=HEADERS,json={"code":"ABCDEFGH"}).status_code,401)
                self.sign_in(a,"alice")
                self.sign_in(b,"bob")
                self.assertFalse(a.get("/api/settings").json()["youtube_configured"])
                self.assertFalse(a.get("/api/settings").json()["cloud_configured"])
                with patch("sentiopilot.web_api.pair",return_value=("https://app.ollabridge.com/v1","alice-token")), \
                     patch("sentiopilot.web_api.OllaBridge") as cloud, \
                     patch("sentiopilot.web_api.save_token") as save:
                    cloud.return_value.models.return_value={"data":[{"id":"alice-model"}]}
                    result=a.post("/api/pair",headers=HEADERS,json={"code":"ABCDEFGH"})
                    self.assertEqual(result.status_code,200,result.text)
                    self.assertEqual(result.json()["models"],["alice-model"])
                    self.assertEqual(cloud.call_args.kwargs["key"],"alice-token")
                    save.assert_not_called()
                    self.assertEqual(a.get("/api/models").json()["models"],["alice-model"])
                    self.assertEqual(cloud.call_args.kwargs["key"],"alice-token")
                    self.assertEqual(b.get("/api/models").status_code,400)
                self.assertFalse(b.get("/api/settings").json()["cloud_configured"])
                body={"url":"abcdefghijk","policy_reviewed":True}
                self.assertEqual(a.post("/api/runs",headers=HEADERS,json=body).status_code,400)
                start=a.post("/api/runs",headers=HEADERS,json={**body,"youtube_key":"personal-youtube","max_comments":9999})
                self.assertEqual(start.status_code,202,start.text)
                rid=start.json()["id"]
                deadline=time.monotonic()+5
                while time.monotonic()<deadline and a.get("/api/runs/"+rid).json()["status"]=="running":
                    time.sleep(.02)
                self.assertEqual(a.get("/api/runs/"+rid+"/report").status_code,200)
                self.assertEqual(a.get("/api/runs/"+rid+"/download").text,"Personal report")
                self.assertEqual(b.get("/api/history").json(),[])
                for suffix in ("","/report","/download"):
                    self.assertEqual(b.get("/api/runs/"+rid+suffix).status_code,404)
                self.assertEqual(a.post("/api/unpair",headers=HEADERS,json={}).status_code,200)
                self.assertFalse(a.get("/api/settings").json()["cloud_configured"])
                self.assertEqual(a.get("/api/history",headers={"Sec-Fetch-Site":"cross-site"}).status_code,403)
                self.assertEqual(a.post("/api/logout",headers=HEADERS,json={}).status_code,200)
                self.assertEqual(a.get("/api/history").status_code,401)
                self.assertTrue(b.get("/api/bootstrap").json()["signed_in"])

    def test_callback_requires_browser_bound_state(self):
        with patch.dict(os.environ,ENV):
            app=create_public_app(secure_cookie=False)
            with TestClient(app) as a:
                b=TestClient(app)
                state=parse_qs(urlparse(a.get("/auth/login",follow_redirects=False).headers["location"]).query)["state"][0]
                with patch("sentiopilot.public_studio.provider_json") as provider:
                    self.assertEqual(b.get("/auth/callback",params={"state":state,"code":"code"},follow_redirects=False).headers["location"],"/?login=failed")
                    provider.assert_not_called()
                self.assertFalse(b.get("/api/bootstrap").json()["signed_in"])
