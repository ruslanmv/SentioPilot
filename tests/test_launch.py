import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sentiopilot.cli import main
from sentiopilot.web_api import RunInput, default_results_dir, resolve_static


class LaunchTests(unittest.TestCase):
    @patch("sentiopilot.web_api.serve")
    def test_default_command(self, serve):
        self.assertEqual(main([]), 0)
        serve.assert_called_once_with(open_browser=True, port=8765)

    @patch("sentiopilot.web_api.serve")
    def test_headless_custom_port(self, serve):
        self.assertEqual(main(["web", "--no-browser", "--port", "8766"]), 0)
        serve.assert_called_once_with(open_browser=False, port=8766)

    def test_ai_is_opt_in(self):
        self.assertFalse(RunInput().use_ai)

    def test_explicit_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"SENTIO_WEB_DIST": tmp, "SENTIO_RESULTS": tmp}):
                self.assertEqual(resolve_static(), Path(tmp).resolve())
                self.assertEqual(default_results_dir(), Path(tmp))
