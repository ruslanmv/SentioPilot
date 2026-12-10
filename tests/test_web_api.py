import tempfile
import time
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from sentiopilot.web_api import create_app

class WebTests(unittest.TestCase):
    def test_demo_pipeline(self):
        with tempfile.TemporaryDirectory() as d:
            client=TestClient(create_app(root=d,static=Path(d)/"dist"))
            headers={"X-SentioPilot":"local"}
            self.assertEqual(client.post("/api/runs",json={"demo":True}).status_code,403)
            self.assertEqual(client.post("/api/runs",json={"url":"invalid"},headers=headers).status_code,400)
            start=client.post("/api/runs",json={"demo":True},headers=headers)
            self.assertEqual(start.status_code,202,start.text)
            rid=start.json()["id"]
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                state=client.get("/api/runs/"+rid).json()
                if state["status"]!="running": break
                time.sleep(.1)
            self.assertEqual(state["status"],"complete",state)
            self.assertTrue(state["metrics"]["complete"])
            report=client.get("/api/runs/"+rid+"/report").json()
            self.assertTrue(report["meta"]["demo"])
            self.assertEqual(report["research"]["total"],18)
            self.assertEqual(len(report["extended"]["chapters"]),12)
            self.assertEqual(client.get("/api/runs/"+rid+"/download").status_code,200)
            self.assertEqual(client.get("/api/history").json()[0]["id"],rid)
            self.assertEqual(client.get("/api/runs/invalid").status_code,404)
