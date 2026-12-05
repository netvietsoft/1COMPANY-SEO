import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from src.seo.crawl import AGENT, ORIGIN, CaptureError, audit_site


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "seo-v2" / "site"


class CrawlTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = shutil.copytree(FIXTURE, Path(temp.name) / "site")
        self.manifest = self.site / "site.json"
        self.capture = json.loads(self.manifest.read_text("utf-8"))
        self.routes = self.capture["routes"]

    def run_capture(self, **limits):
        self.manifest.write_text(json.dumps(self.capture), "utf-8")
        with patch("socket.socket", side_effect=AssertionError("Unexpected socket")):
            return audit_site(self.site, **limits)

    def test_seeded_capture_deterministic_and_evidenced(self):
        report = self.run_capture()
        self.assertEqual(report, self.run_capture())
        found = {(f["code"], f["url"]) for f in report["findings"]}
        self.assertIn(("REDIRECT_LOOP", ORIGIN + "/a"), found)
        self.assertIn(("CANONICAL_TARGET_DIFFERS", ORIGIN + "/guide"), found)
        self.assertIn(("NOINDEX_ON_INTENDED_INDEXABLE", ORIGIN + "/guide"), found)
        self.assertIn(("RENDERED_SNAPSHOT_DIFFERS", ORIGIN + "/guide"), found)
        self.assertIn(("SITEMAP_LOCATION_INVALID", ORIGIN + "/sitemap.xml"), found)
        self.assertIn(("HTTP_STATUS", ORIGIN + "/gone"), found)
        self.assertEqual(report["actual_index"], "UNKNOWN")
        for page in report["pages"]:
            self.assertEqual(page["actual_index"], "UNKNOWN")
        guide = next(p for p in report["pages"] if p["url"] == ORIGIN + "/guide")
        self.assertEqual(guide["title"], "Buying guide")
        self.assertEqual(len(guide["sha256"]), 64)
        self.assertNotEqual(guide["sha256"], guide["rendered_sha256"])

    def test_disallowed_body_is_never_opened(self):
        self.routes["/restricted/"]["body"] = "../must-not-open"
        report = self.run_capture()
        page = next(p for p in report["pages"] if p["url"].endswith("/restricted/"))
        self.assertEqual(page["state"], "ROBOTS_DISALLOWED")
        self.assertNotIn("status", page)
        self.assertNotIn("noindex", page)
        self.assertIn("ROBOTS_BLOCKS_NOINDEX_VERIFICATION", [f["code"] for f in report["findings"]])

    def test_disjoint_specific_robots_groups_merge_with_longest_allow(self):
        self.routes["/restricted/"]["body"] = "guide.html"
        (self.site / "robots.txt").write_text(
            f"User-agent: *\nDisallow: /\nUser-agent: {AGENT}\nDisallow: /g*\n"
            f"User-agent: {AGENT}\nAllow: /guide$\n", "utf-8")
        result = self.run_capture()
        states = {p["url"]: p["state"] for p in result["pages"]}
        self.assertEqual(states[ORIGIN + "/guide"], "CAPTURED")
        self.assertEqual(states[ORIGIN + "/gone"], "ROBOTS_DISALLOWED")

    def test_redirects_and_external_links_cannot_open_network(self):
        report = self.run_capture()
        blocked = [f["url"] for f in report["findings"] if f["code"] == "REDIRECT_TARGET_BLOCKED"]
        self.assertEqual(set(blocked), {ORIGIN + "/outside", ORIGIN + "/local"})
        self.assertTrue(all(p["url"].startswith(ORIGIN + "/") for p in report["pages"]))

    def test_page_depth_and_byte_limits(self):
        report = self.run_capture(max_pages=1)
        self.assertEqual(len(report["pages"]), 1)
        self.assertGreater(report["stops"]["MAX_PAGES"], 0)
        report = self.run_capture(max_depth=0)
        self.assertTrue(all(p["depth"] == 0 for p in report["pages"]))
        self.assertGreater(report["stops"]["MAX_DEPTH"], 0)
        report = self.run_capture(max_bytes=100)
        self.assertGreater(report["stops"]["MAX_BYTES"], 0)
        self.assertTrue(all(p["state"] == "BYTE_LIMIT" for p in report["pages"]))
        with self.assertRaises(CaptureError):
            self.run_capture(max_bytes=1)
        for kwargs in [{"max_pages": 0}, {"max_depth": -1}, {"max_bytes": 10000000},
                       {"max_pages": True}]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.run_capture(**kwargs)

    def test_missing_capture_does_not_imply_404(self):
        del self.routes["/gone"]
        report = self.run_capture()
        page = next(p for p in report["pages"] if p["url"].endswith("/gone"))
        self.assertEqual(page["state"], "NOT_CAPTURED")
        self.assertNotIn("status", page)

    def test_bad_robots_or_capture_path_rejected(self):
        self.routes["/robots.txt"]["status"] = 503
        with self.assertRaisesRegex(CaptureError, "robots policy"):
            self.run_capture()
        self.routes["/robots.txt"]["status"] = 200
        for name in ["../outside.html", "D:/outside.html", "//host/share", "NUL"]:
            with self.subTest(name=name), self.assertRaises(CaptureError):
                self.routes["/"]["body"] = name
                self.run_capture()

    def test_explicit_fixture_marker_required(self):
        self.capture["fixture"] = False
        with self.assertRaisesRegex(CaptureError, "fixture"):
            self.run_capture()

    def test_invalid_sitemap_records_finding(self):
        (self.site / "sitemap.xml").write_text("<urlset>", "utf-8")
        report = self.run_capture()
        self.assertIn("SITEMAP_INVALID_OR_UNSUPPORTED", [f["code"] for f in report["findings"]])
