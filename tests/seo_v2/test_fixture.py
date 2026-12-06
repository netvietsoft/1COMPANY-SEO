import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from src.seo.fixture import CAMPAIGN, TENANT, encode, execute, snapshot


class OfflineCampaignTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def artifact(self, digest):
        return self.base / "artifacts" / TENANT / CAMPAIGN / f"{digest}.json"

    def test_resume_end_to_end_and_replay_has_no_duplicate_jobs(self):
        self.assertTrue(execute("step", self.base)["worked"])
        with self.assertRaisesRegex(ValueError, "1 of 6"):
            execute("verify", self.base)
        result = execute("fixture", self.base)
        self.assertEqual((result["verdict"], result["business_outcome"]), ("FIXTURE_VERIFIED", "UNKNOWN"))
        self.assertEqual(execute("fixture", self.base), result)
        status = execute("status", self.base)
        self.assertEqual([job["attempt"] for job in status["jobs"]], [1] * 6)
        self.assertEqual(len(status["measurements"]), 1)
        reports = [json.loads(self.artifact(h).read_bytes()) for h in result["station_hashes"]]
        self.assertEqual(len({r["session_id"] for r in reports}), 6)
        self.assertEqual(reports[2]["output"]["actual_index"], "UNKNOWN")
        self.assertEqual(reports[4]["output"]["totals"]["ctr"], 0.1)
        self.assertFalse(reports[3]["output"]["publish_allowed"])

    def test_corrupt_dependency_blocks_next_station(self):
        digest = execute("step", self.base)["artifact_sha256"]
        self.artifact(digest).write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "Modified artifact at S1"):
            execute("step", self.base)
        self.assertEqual(execute("status", self.base)["jobs"][1]["state"], "BLOCKED")

    def test_forged_content_with_a_matching_digest_fails_replay(self):
        digest = execute("step", self.base)["artifact_sha256"]
        report = json.loads(self.artifact(digest).read_bytes())
        report["output"]["external_budget"] = False
        data = encode(report)
        other = hashlib.sha256(data).hexdigest()
        self.artifact(other).write_bytes(data)
        # Deliberately model a producer recording bad data; verifying the hash alone would pass.
        with closing(sqlite3.connect(self.base / "queue.sqlite3")) as db:
            db.execute("UPDATE seo_job SET artifact_sha256=? WHERE station=1", (other,))
            db.commit()
        with self.assertRaisesRegex(ValueError, "provenance mismatch at S1"):
            execute("verify", self.base)

    def test_missing_and_symlinked_evidence(self):
        digest = execute("step", self.base)["artifact_sha256"]
        path = self.artifact(digest)
        other = self.base / "other.json"
        path.rename(other)
        with self.assertRaises(OSError):
            execute("verify", self.base)
        try:
            path.symlink_to(other)
        except OSError:
            return  # Windows may require a separate privilege; the missing file case still ran.
        with self.assertRaisesRegex(ValueError, "Linked path"):
            execute("verify", self.base)

    def test_restored_snapshot_requires_ledger_and_due_measurement(self):
        original = self.base / "original"
        result = execute("fixture", original)
        restored = Path(snapshot(original, self.base / "backup")["snapshot_store"])
        self.assertEqual(execute("verify", restored), result)
        with self.assertRaisesRegex(ValueError, "new destination"):
            snapshot(original, self.base / "backup")
        ledger = restored / "fixture-policy.sqlite3"
        ledger.rename(restored / "held.sqlite3")
        with self.assertRaises((ValueError, OSError, sqlite3.Error)):
            execute("verify", restored)
        self.assertFalse(ledger.exists())
        (restored / "held.sqlite3").rename(ledger)
        with closing(sqlite3.connect(restored / "queue.sqlite3")) as db:
            db.execute("DELETE FROM seo_measurement")
            db.commit()
        with self.assertRaisesRegex(ValueError, "schedule"):
            execute("verify", restored)
        self.assertEqual(execute("verify", original), result)
