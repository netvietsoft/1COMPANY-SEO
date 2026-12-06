import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.seo.captures import collect_pilot, replay_capture, save_capture


class CaptureTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.where = Path(tmp.name)
        self.scope = {"tenant": "test", "asset": "example.invalid"}
        self.meta = dict(url="https://example.invalid/path", fetched_at="2026-12-06T10:00:00Z",
                         content_type="text/html; charset=utf-8", http_status=200)
        self.body = (b'<head><meta name="description" content="Test"><link rel="canonical" href="/path"></head>'
                     b'<body><meta name="description" content="ignored"></body>')

    def test_replay_exact_bytes_and_tamper(self):
        ref = save_capture(self.where, [(self.meta, self.body)], **self.scope)
        self.assertEqual(save_capture(self.where, [(self.meta, self.body)], **self.scope), ref)
        result = replay_capture(self.where, ref, **self.scope)
        page = result["pages"][0]
        self.assertEqual((page["descriptions_with_text"], page["canonical_count"], page["self_canonical"]), (1, 1, True))
        body = self.where / "captures" / (page["sha256"] + ".bin")
        body.write_bytes(self.body + b" ")
        with self.assertRaisesRegex(ValueError, "differs"):
            replay_capture(self.where, ref, **self.scope)
        body.unlink()
        with self.assertRaises(FileNotFoundError):
            replay_capture(self.where, ref, **self.scope)

    def test_scope_and_version_pinning(self):
        ref = save_capture(self.where, [(self.meta, self.body)], **self.scope)
        with self.assertRaisesRegex(ValueError, "scope"):
            replay_capture(self.where, ref, tenant="other", asset="example.invalid")
        with patch("src.seo.captures.PARSER", "different-version"), self.assertRaisesRegex(ValueError, "version"):
            replay_capture(self.where, ref, **self.scope)
        with self.assertRaisesRegex(ValueError, "digest"):
            replay_capture(self.where, "../escape", **self.scope)
        with self.assertRaisesRegex(ValueError, "outside"):
            save_capture(self.where, [(dict(self.meta, url="https://other.invalid/"), self.body)], **self.scope)

    def test_fixed_pilot_stops_on_robots_denial(self):
        class Response:
            returncode = 0
            stdout = b"User-Agent: *\nDisallow: /\n\n200|text/plain"
        with patch("src.seo.captures.subprocess.run", return_value=Response()) as fetch:
            with self.assertRaisesRegex(ValueError, "robots"):
                collect_pilot(self.where, tenant="matanhsang", asset="matanhsang.com")
            self.assertEqual(fetch.call_count, 1)
