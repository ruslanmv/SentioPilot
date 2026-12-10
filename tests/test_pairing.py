import unittest
from unittest.mock import patch, MagicMock
from sentiopilot.pairing import pair, normalize_base

class PairingTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_base("https://app.ollabridge.com"), "https://app.ollabridge.com/v1")
        with self.assertRaises(ValueError):
            normalize_base("http://example.org")
    @patch("sentiopilot.pairing.build_opener")
    def test_pair(self, opener):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b'{"ok":true,"token":"fake-test-token"}'
        opener.return_value.open.return_value = response
        base, token = pair("ABCD-1234")
        self.assertEqual(token, "fake-test-token")
        self.assertEqual(base, "https://app.ollabridge.com/v1")
        request = opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url,"https://app.ollabridge.com/pair")
        self.assertIn(b"ABCD1234", request.data)
    def test_invalid_code(self):
        with self.assertRaises(ValueError):
            pair("short")
