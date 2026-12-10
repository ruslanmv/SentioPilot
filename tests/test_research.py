import json
import tempfile
import unittest
from pathlib import Path
from sentiopilot.cloud import validate_insight, redact, OllaBridge
from sentiopilot.research import research, cluster_vectors, FIRST_VIDEO


class MockCloud:
    model = "mock"
    def cluster_insight(self, evidence, count, terms, question):
        return validate_insight({"title":"Test cluster","direction":"Mixed views","insight":"Review the evidence",
            "action":"Validate the sample","caveat":"Exploratory","evidence_ids":[evidence[0]["id"]]},
            {x["id"] for x in evidence})


class ResearchTests(unittest.TestCase):
    def fixture(self, path):
        texts = ["I lost my job after 15 years and have a mortgage", "My job was eliminated after budget cuts",
                 "I lost my job and worry about bills", "I started a cleaning business after retraining",
                 "I started a new business and retraining", "A new business and skilled trade are options",
                 "Thank you for sharing your family time", "Good luck to your family and children",
                 "Family time with children matters"]
        path.write_text("\n".join(json.dumps({"id":str(i),"text":t,"likes":i}) for i,t in enumerate(texts)))

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); self.fixture(root/"input.jsonl")
            r=research(root/"input.jsonl",root/"out",k=3)
            self.assertEqual(sum(c["count"] for c in r["clusters"]),9)
            self.assertEqual(len(r["points"]),9)
            self.assertEqual(r["overview_method"], "descriptive_baseline")
            self.assertTrue((root/"out/research_report.md").exists())
            for c in r["clusters"]:
                for e in c["evidence"]:
                    self.assertNotIn(e["id"],[n["id"] for n in e["similar"]])
                    for n in e["similar"]:
                        self.assertTrue(n["text"])

    def test_ai(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); self.fixture(root/"input.jsonl")
            with self.assertRaises(ValueError):
                research(root/"input.jsonl",root/"out",cloud=MockCloud(),use_ai=True)
            r=research(root/"input.jsonl",root/"out",k=3,cloud=MockCloud(),use_ai=True,allow_model_processing=True)
            self.assertEqual(r["ai_failures"],0)
            self.assertEqual(r["overview_method"], "ollabridge")
            for c in r["clusters"]:
                self.assertEqual(c["method"],"ollabridge")
                self.assertIn(c["insight"]["evidence_ids"][0],[e["id"] for e in c["evidence"]])

    def test_invalid_evidence(self):
        with self.assertRaises(ValueError):
            validate_insight({"title":"x","direction":"x","insight":"x","action":"x","caveat":"x",
                              "evidence_ids":["invented"]},{"E1"})

    def test_redact(self):
        self.assertNotIn("alice@example.com",redact("Email alice@example.com or @alice"))
        self.assertNotIn("@alice",redact("Email alice@example.com or @alice"))

    def test_small_sample(self):
        result=cluster_vectors(["one comment"])
        self.assertEqual(len(result[1]),1)

    def test_embedding_routes(self):
        for base in ("https://example.com/v1", "https://example.com/ollama/v1"):
            cloud = OllaBridge(base=base, embedding_model="test")
            def request(url, payload):
                self.assertEqual(url, "https://example.com/ollama/api/embeddings")
                self.assertEqual(payload["model"], "test")
                return {"embedding": [1.0, 0.0]}
            cloud.request = request
            self.assertEqual(cloud.embed("text"), [1.0, 0.0])

    def test_reject_gateway_stub(self):
        from sentiopilot.cloud import CloudError
        cloud = OllaBridge(base="https://example.com/v1")
        cloud.request = lambda *args: {"ollabridge": {"stub": True}}
        with self.assertRaises(CloudError):
            cloud.cluster_insight([{"id":"E1","text":"Example"}], 1, [], "Question")

    def test_default_url(self):
        self.assertTrue(OllaBridge(base="https://ruslanmv-ollabridge-cloud.hf.space/v1").base.endswith("/v1"))
        self.assertIn("481aTyNjJwM",FIRST_VIDEO)
