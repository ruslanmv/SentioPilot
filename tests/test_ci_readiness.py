"""Regression coverage for the CI startup probe."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

spec = importlib.util.spec_from_file_location(
    "smoke_hosted", Path(__file__).resolve().parents[1] / "scripts" / "smoke_hosted.py")
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


class HostedReadinessTests(unittest.TestCase):
    def test_refused_and_reset_connections_are_retried(self):
        with patch.object(smoke, "request", side_effect=[
            URLError(ConnectionRefusedError("starting")),
            ConnectionResetError("starting"),
            b'{"status":"ok"}',
        ]) as fetch:
            smoke.wait_ready("http://127.0.0.1:7860", timeout=1, interval=0)
        self.assertEqual(fetch.call_count, 3)

    def test_timeout_remains_failure(self):
        with patch.object(smoke, "request", side_effect=ConnectionResetError("not ready")):
            with self.assertRaisesRegex(RuntimeError, "Studio not ready"):
                smoke.wait_ready("http://127.0.0.1:7860", timeout=.01, interval=.001)
