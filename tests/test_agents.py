import json
import tempfile
import unittest
from pathlib import Path
from sentiopilot.agents import load_agents, case_source, extend_report, validate_chapter

class MockCloud:
    base="https://example.test/v1"
    model="mock"
    def __init__(self): self.calls=0
    def request(self,url,payload):
        self.calls+=1
        data={"summary":"Scope","paragraphs":[{"text":"Review evidence","evidence_ids":["E1"]}],
              "actions":[{"text":"Test an action","evidence_ids":["E1"]}],"caveat":"Exploratory"}
        return {"choices":[{"message":{"content":json.dumps(data)}}]}

class AgentTests(unittest.TestCase):
    def test_profiles(self):
        self.assertEqual(len(load_agents()),12)
        self.assertEqual(len(load_agents("general")),5)
    def test_offline(self):
        with tempfile.TemporaryDirectory() as d:
            r=extend_report(case_source(),d)
            self.assertEqual(len(r["chapters"]),12)
            self.assertEqual(r["editor"]["status"],"offline")
            self.assertTrue((Path(d)/"extended_report.md").exists())
            self.assertEqual(r["evidence_pool_size"],26)
            self.assertEqual(r["source_records"],18)
    def test_ai_resume(self):
        with tempfile.TemporaryDirectory() as d:
            cloud=MockCloud()
            with self.assertRaises(ValueError):
                extend_report(case_source(),d,cloud=cloud,use_ai=True)
            r=extend_report(case_source(),d,selected_ids=["experience"],cloud=cloud,use_ai=True,allow_model_processing=True)
            self.assertEqual(cloud.calls,2)
            self.assertEqual(r["chapters"][0]["status"],"ollabridge")
            self.assertIn(r["chapters"][0]["paragraphs"][0]["evidence_ids"][0],r["chapters"][0]["selected_ids"])
            r=extend_report(case_source(),d,selected_ids=["experience","meaning"],cloud=cloud,use_ai=True,allow_model_processing=True)
            self.assertEqual(cloud.calls,4)
            self.assertEqual(len(r["chapters"]),2)
    def test_invalid_reference(self):
        with self.assertRaises(ValueError):
            validate_chapter({"summary":"x","paragraphs":[{"text":"x","evidence_ids":["bad"]}],
                              "actions":[{"text":"x","evidence_ids":["E1"]}],"caveat":"x"},{"E1"})
    def test_custom(self):
        a={"id":"new","role":"Analyst","title":"New lens","focus":"Explore evidence","keywords":["work"]}
        self.assertEqual(load_agents(config={"version":1,"agents":[a]})[0]["id"],"new")
