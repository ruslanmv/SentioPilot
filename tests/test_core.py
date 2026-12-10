import json
import tempfile
import unittest
from pathlib import Path
from sentiopilot.youtube import video_id, collect, APIError
from sentiopilot.analysis import baseline, profile, rank
from sentiopilot.llm import validate
from sentiopilot.pipeline import analyze


def comment(cid, text):
    return {"id": cid, "snippet": {"textOriginal": text, "likeCount": 1}}


class FakeClient:
    requests = 0
    def pages(self, endpoint, **params):
        self.requests += 1
        if endpoint == "commentThreads":
            yield {"snippet": {"topLevelComment": comment("t1", "I was laid off"), "totalReplyCount": 2}}
        else:
            yield comment("r1", "I started a business")
            yield comment("r2", "Good luck")


class CoreTests(unittest.TestCase):
    def test_video_id(self):
        for value in ("481aTyNjJwM", "https://m.youtube.com/watch?v=481aTyNjJwM", "https://youtu.be/481aTyNjJwM"):
            self.assertEqual(video_id(value), "481aTyNjJwM")
        with self.assertRaises(ValueError):
            video_id("https://evil.example/watch?v=481aTyNjJwM")

    def test_collector_replies(self):
        with tempfile.TemporaryDirectory() as d:
            result = collect(FakeClient(), "481aTyNjJwM", d)
            self.assertEqual(result["records"], 3)
            self.assertEqual(result["replies"], 2)
            self.assertTrue(result["completed_requested_traversal"])

    def test_collector_limit(self):
        with tempfile.TemporaryDirectory() as d:
            result = collect(FakeClient(), "481aTyNjJwM", d, 2)
            self.assertEqual(result["records"], 2)
            self.assertFalse(result["completed_requested_traversal"])

    def test_baseline(self):
        result = baseline("I was laid off after 18 years. My family supports me.", profile("employment"))
        self.assertTrue(result["firsthand"])
        self.assertIn("job_loss", result["topics"])
        self.assertNotIn("ai_disruption", baseline("I paid the bills", profile("employment"))["topics"])

    def test_evidence(self):
        cfg = profile("employment")
        valid = {"topics": {"job_loss": ["laid off"]}, "firsthand": True, "firsthand_evidence": "I was"}
        self.assertTrue(validate(valid, "I was laid off", cfg)["firsthand"])
        valid["topics"]["job_loss"] = ["invented"]
        with self.assertRaises(ValueError):
            validate(valid, "I was laid off", cfg)

    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "input.jsonl"
            path.write_text(json.dumps({"id": "a", "text": "I was laid off after 18 years", "likes": 1}) + "\n" +
                            json.dumps({"id": "b", "text": "Good luck", "likes": 200}) + "\n")
            result = analyze(path, Path(d) / "out", "employment")
            self.assertEqual(result["total_comments"], 2)
            self.assertEqual(result["topic_counts"]["job_loss"], 1)
            coded = [json.loads(x) for x in (Path(d) / "out/coded.jsonl").read_text().splitlines()]
            self.assertEqual(coded[0]["id"], "a")
            self.assertNotIn("text", coded[0])

    def test_policy_gate(self):
        with tempfile.TemporaryDirectory() as d:
            collect(FakeClient(), "481aTyNjJwM", d)
            with self.assertRaises(ValueError):
                analyze(Path(d) / "comments.jsonl", d, "employment")


if __name__ == "__main__":
    unittest.main()
