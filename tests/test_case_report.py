import json
import unittest
from importlib.resources import files

class CaseReportTests(unittest.TestCase):
    def test_evidence_and_counts(self):
        report = json.loads(files("sentiopilot").joinpath("profiles", "first_case_report.json").read_text())
        self.assertEqual(report["sample_size"], len(report["evidence"]))
        self.assertEqual(report["sample_size"], sum(c["count"] for c in report["counts"]))
        ids = {e["id"] for e in report["evidence"]}
        for f in report["findings"]:
            self.assertTrue(set(f["ids"]) <= ids)
