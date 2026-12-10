import unittest
from streamlit.testing.v1 import AppTest

class AgentUITests(unittest.TestCase):
    def test_curated_team(self):
        app=AppTest.from_string("""
import tempfile
from sentiopilot.agents import case_source
from sentiopilot.agent_ui import render_agents
render_agents(case_source(), tempfile.mkdtemp(), "https://app.ollabridge.com", "mock", "test")
""").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.multiselect[0].value),12)
