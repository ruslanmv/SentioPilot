import json
import unittest
from importlib.resources import files

class ExampleTests(unittest.TestCase):
    def test_example_integrity(self):
        r=json.loads(files("sentiopilot").joinpath("profiles","first_case_extended_example.json").read_text())
        self.assertEqual(len(r["chapters"]),12)
        self.assertEqual(r["evidence_pool_size"],len(r["evidence"]))
        ids={e["id"] for e in r["evidence"]}
        for c in r["chapters"]+[r["editor"]]:
            self.assertEqual(c["status"],"manual_example")
            for s in c["paragraphs"]+c["actions"]:
                self.assertTrue(set(s["evidence_ids"])<=ids)
