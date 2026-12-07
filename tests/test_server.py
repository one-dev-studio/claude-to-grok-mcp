import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import server  # noqa: E402

URL = "https://example.invalid/<your-webhook-url>"
SECRET = "fake-secret"
ENV = {"CLAUDE_INBOX_WEBHOOK_URL": URL, "CLAUDE_INBOX_WEBHOOK_SECRET": SECRET}


class Resp:
    status = 202

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class SendTests(unittest.TestCase):
    def test_happy_path(self):
        with mock.patch.dict(os.environ, ENV, clear=True), \
                mock.patch("socket.gethostname", return_value="host-a"), \
                mock.patch("urllib.request.urlopen", return_value=Resp()) as up:
            out = server.send_to_bot_impl("Ops Bot", "hi", card="C-1", urgent=True)
        self.assertEqual(out, {"ok": True, "status": 202})
        req = up.call_args[0][0]
        self.assertEqual(req.full_url, URL)
        self.assertEqual(req.get_header("Authorization"), f"Bearer {SECRET}")
        body = json.loads(req.data)
        self.assertEqual(body, {"to_bot": "Ops Bot", "from": "host-a", "message": "hi",
                                "card": "C-1", "urgent": True})

    def test_from_uses_label(self):
        env = dict(ENV, CLAUDE_SESSION_LABEL="s1")
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch("socket.gethostname", return_value="host-a"), \
                mock.patch("urllib.request.urlopen", return_value=Resp()) as up:
            server.send_to_bot_impl("x", "m")
        self.assertEqual(json.loads(up.call_args[0][0].data)["from"], "host-a (s1)")

    def test_too_long(self):
        with mock.patch.dict(os.environ, ENV, clear=True), \
                mock.patch("urllib.request.urlopen", return_value=Resp()) as up:
            out = server.send_to_bot_impl("x", "a" * 8001)
            ok = server.send_to_bot_impl("x", "a" * 8000)
        self.assertFalse(out["ok"])
        up.assert_called_once()
        self.assertTrue(ok["ok"])

    def test_missing_env(self):
        with mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch("urllib.request.urlopen") as up:
            out = server.send_to_bot_impl("x", "m")
        self.assertFalse(out["ok"])
        up.assert_not_called()

    def test_env_file(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as fh:
            fh.write(f"CLAUDE_INBOX_WEBHOOK_URL={URL}\nCLAUDE_INBOX_WEBHOOK_SECRET={SECRET}\n")
        try:
            with mock.patch.dict(os.environ, {"CLAUDE_INBOX_ENV_FILE": fh.name}, clear=True), \
                    mock.patch("urllib.request.urlopen", return_value=Resp()) as up:
                out = server.send_to_bot_impl("x", "m")
        finally:
            os.unlink(fh.name)
        self.assertTrue(out["ok"])
        self.assertEqual(up.call_args[0][0].get_header("Authorization"), f"Bearer {SECRET}")

    def test_error_does_not_leak(self):
        with mock.patch.dict(os.environ, ENV, clear=True), \
                mock.patch("urllib.request.urlopen", side_effect=OSError(f"fail {URL} {SECRET}")):
            out = server.send_to_bot_impl("x", "m")
        self.assertFalse(out["ok"])
        text = json.dumps(out)
        self.assertNotIn(SECRET, text)
        self.assertNotIn(URL, text)


class ListBotsTests(unittest.TestCase):
    def test_reads_file(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump({"bots": [{"name": "Fake Bot", "id": "00000000-0000-4000-8000-000000000009"}]}, fh)
        try:
            with mock.patch.dict(os.environ, {"GROK_BOTS_FILE": fh.name}, clear=True):
                out = server.list_bots_impl()
        finally:
            os.unlink(fh.name)
        self.assertEqual(out["bots"][0]["name"], "Fake Bot")

    def test_unset(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(server.list_bots_impl()["ok"])


if __name__ == "__main__":
    unittest.main()
