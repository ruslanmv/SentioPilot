import tempfile
import unittest
from fastapi.testclient import TestClient
from sentiopilot.web_api import create_app

class HostingTests(unittest.TestCase):
    def test_public_demo_has_no_live_capabilities(self):
        with tempfile.TemporaryDirectory() as d:
            client=TestClient(create_app(root=d,hosted_mode="demo"))
            h={"X-SentioPilot":"local"}
            self.assertEqual(client.get("/api/bootstrap").json()["mode"],"demo")
            self.assertFalse(client.get("/api/settings").json()["cloud_configured"])
            self.assertEqual(client.post("/api/pair",headers=h,json={"code":"ABCD1234"}).status_code,403)
            self.assertEqual(client.get("/api/models").status_code,403)
            self.assertEqual(client.post("/api/runs",headers=h,json={"url":"https://youtu.be/481aTyNjJwM"}).status_code,403)
    def test_private_requires_key_for_all_data(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                create_app(root=d,hosted_mode="private",access_key="short")
            key="test-only-key-not-a-real-secret"
            client=TestClient(create_app(root=d,hosted_mode="private",access_key=key))
            self.assertTrue(client.get("/api/bootstrap").json()["requires_access_key"])
            for path in ["settings","models","history","runs/"+"a"*32,"runs/"+"a"*32+"/report","runs/"+"a"*32+"/download"]:
                self.assertEqual(client.get("/api/"+path).status_code,401)
            self.assertEqual(client.post("/api/pair",json={"code":"ABCD1234"},headers={"X-SentioPilot":"local"}).status_code,401)
            # Private readiness must authenticate too; a 401 is not a startup failure.
            self.assertEqual(client.get("/api/health").status_code,401)
            self.assertEqual(client.get("/api/health",headers={"X-Sentio-Access":key}).json(),{"status":"ok"})
            self.assertEqual(client.get("/api/settings",headers={"X-Sentio-Access":key}).status_code,200)
            self.assertEqual(client.get("/api/history",headers={"X-Sentio-Access":key}).status_code,200)
            self.assertEqual(client.get("/api/settings",headers={"X-Sentio-Access":key,"Sec-Fetch-Site":"cross-site"}).status_code,403)

    def test_public_image_cannot_enable_private_mode(self):
        import importlib.util
        from pathlib import Path
        from unittest.mock import patch
        spec = importlib.util.spec_from_file_location(
            "hf_start", Path(__file__).resolve().parents[1]/"hf"/"hf_start.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as d:
            marker = Path(d)/"deployment-mode.txt"
            marker.write_text("public-demo\n")
            with patch.dict("os.environ", {"SENTIO_HF_MODE":"private"}):
                self.assertEqual(module.deployment_mode(marker), "demo")
                marker.write_text("configurable\n")
                self.assertEqual(module.deployment_mode(marker), "private")
                marker.write_text("private-production\n")
                with patch.dict("os.environ", {"SENTIO_HF_MODE":"demo"}):
                    self.assertEqual(module.deployment_mode(marker), "private")
                marker.write_text("invalid\n")
                with self.assertRaises(RuntimeError):
                    module.deployment_mode(marker)

    def test_production_no_synthetic_runs_or_history(self):
        import json
        from pathlib import Path
        key = "test-only-key-not-a-real-secret"
        headers = {"X-Sentio-Access": key, "X-SentioPilot": "local"}
        with tempfile.TemporaryDirectory() as d:
            old = Path(d)/("a"*32)
            old.mkdir()
            (old/"studio.json").write_text(json.dumps({"demo":True,"video_id":"synthetic"}))
            (old/"research.json").write_text("{}")
            (old/"extended_report.json").write_text("{}")
            client = TestClient(create_app(root=d, hosted_mode="private", access_key=key))
            self.assertEqual(client.post("/api/runs", headers=headers, json={"demo":True}).status_code,403)
            self.assertEqual(client.get("/api/history",headers=headers).json(),[])
            for suffix in ("","/report","/download"):
                self.assertEqual(client.get("/api/runs/"+old.name+suffix,headers=headers).status_code,404)

    def test_unconfigured_production_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            client=TestClient(create_app(root=d,hosted_mode="private",allow_unconfigured_private=True))
            self.assertTrue(client.get("/api/bootstrap").json()["configuration_required"])
            for path in ("settings","history","health","models"):
                self.assertEqual(client.get("/api/"+path).status_code,503)
            self.assertEqual(client.post("/api/runs",headers={"X-SentioPilot":"local"},json={"demo":True}).status_code,503)
