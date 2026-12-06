from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from src.seo.queue import CampaignQueue, QueueError


class QueueTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "queue.db"
        self.now = 100
        self.q = self.reopen()
        self.key = ("tenant-a", "camp-a")
        self.brief = {"scope": "offline-fixture"}

    def reopen(self):
        return CampaignQueue(self.path, clock=lambda: self.now)

    def claim(self, owner="worker"):
        return self.q.claim(*self.key, owner)

    def test_scope_and_idempotency(self):
        for tenant, scope in [("", "offline"), ("tenant-a", []), ("tenant-a", "  ")]:
            with self.subTest(tenant=tenant, scope=scope), self.assertRaises(QueueError):
                self.q.init(tenant, "camp-a", {"scope": scope})
        with self.assertRaises(QueueError):
            self.q.init(*self.key, {**self.brief, "tenant_id": "tenant-b"})
        self.assertTrue(self.q.init(*self.key, self.brief))
        self.assertFalse(self.reopen().init(*self.key, self.brief))
        with self.assertRaises(QueueError):
            self.q.init(*self.key, {"scope": "different"})
        self.assertEqual(len(self.q.events(*self.key)), 1)

    def test_six_stations_lease_to_verified_with_independent_sessions(self):
        self.q.init(*self.key, self.brief)
        for stage in range(1, 7):
            claim = self.claim()
            self.assertEqual(claim["station"], stage)
            self.assertIsNone(self.claim("second-worker"))
            with self.assertRaises(QueueError):
                self.q.complete(*self.key, claim["token"], "bad-session", "not-a-digest")
            if stage > 1:
                with self.assertRaises(QueueError):
                    self.q.complete(*self.key, claim["token"], "session-1", "d" * 64)
            self.q.complete(*self.key, claim["token"], f"session-{stage}", "d" * 64)
            with self.assertRaises(QueueError):
                self.q.complete(*self.key, claim["token"], "late-session", "e" * 64)
            self.q = self.reopen()
        self.assertIsNone(self.claim())
        status = self.q.status(*self.key)
        self.assertEqual(status["state"], "REPORTS_VERIFIED")
        self.assertEqual([j["attempt"] for j in status["jobs"]], [1] * 6)
        self.assertEqual([event["station"] for event in self.q.events(*self.key)
                          if event["action"] == "SUCCEEDED"], list(range(1, 7)))

    def test_two_concurrent_workers_have_one_lease(self):
        self.q.init(*self.key, self.brief)
        barrier = Barrier(2)

        def attempt_claim(worker):
            db = self.reopen()
            barrier.wait(timeout=10)
            return db.claim(*self.key, worker)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt_claim, ["a", "b"]))
        self.assertEqual(sum(result is not None for result in results), 1)

    def test_crash_recovers_at_first_unfinished_station_and_fences_old_worker(self):
        self.q.init(*self.key, self.brief)
        first = self.claim()
        self.q.complete(*self.key, first["token"], "session-1", "f" * 64)
        abandoned = self.q.claim(*self.key, "w", lease_seconds=5)
        self.now += 3
        self.assertEqual(self.q.heartbeat(*self.key, abandoned["token"], 20), self.now + 20)
        self.now += 3
        self.assertIsNone(self.reopen().claim(*self.key, "new-worker"))
        self.now += 17
        with self.assertRaises(QueueError):
            self.q.complete(*self.key, abandoned["token"], "stale-writer", "f" * 64)
        self.assertEqual(self.reopen().tick(*self.key)["leases_recovered"], 1)
        new = self.claim("new-worker")
        self.assertEqual((new["station"], new["attempt"]), (2, 2))
        for action in (lambda: self.q.heartbeat(*self.key, abandoned["token"]),
                       lambda: self.q.fail(*self.key, abandoned["token"], "AUTH")):
            with self.assertRaises(QueueError):
                action()

    def test_retry_after_and_retry_ceiling(self):
        self.q.init(*self.key, self.brief)
        for attempt in range(1, 4):
            claim = self.claim()
            self.assertEqual(claim["attempt"], attempt)
            result = self.q.fail(*self.key, claim["token"], "RATE_LIMIT", retry_after=40)
            self.assertEqual(result, "RETRY_WAIT" if attempt < 3 else "BLOCKED")
            self.now += 39
            self.assertIsNone(self.claim())
            self.now += 1
        self.assertIsNone(self.claim())
        self.assertEqual(self.q.status(*self.key)["jobs"][0]["last_error"], "RATE_LIMIT")

    def test_lease_expiration_is_bounded(self):
        self.q.init(*self.key, self.brief)
        for attempt in range(1, 4):
            self.assertEqual(self.claim()["attempt"], attempt)
            self.now += 301
        self.assertIsNone(self.claim())
        self.assertEqual(self.q.status(*self.key)["state"], "BLOCKED")

    def test_uncertain_and_nonretryable_errors(self):
        for code, state in [("UNCERTAIN", "RECONCILE"), ("AUTH", "BLOCKED"), ("POLICY", "BLOCKED")]:
            key = ("tenant", code)
            self.q.init(*key, self.brief)
            token = self.q.claim(*key, "worker")["token"]
            self.assertEqual(self.q.fail(*key, token, code), state)
            self.now += 5000
            self.assertIsNone(self.reopen().claim(*key, "worker"))
            self.assertEqual(self.q.status(*key)["state"], state)

    def test_tenant_scoping_and_lease_secrecy(self):
        self.q.init(*self.key, self.brief)
        token = self.claim()["token"]
        other = ("tenant-b", self.key[1])
        with self.assertRaises(QueueError):
            self.q.status(*other)
        self.q.init(*other, self.brief)
        for op in (lambda: self.q.heartbeat(*other, token),
                   lambda: self.q.complete(*other, token, "s", "d" * 64),
                   lambda: self.q.fail(*other, token, "DATA")):
            with self.assertRaises(QueueError):
                op()
        self.assertEqual(self.q.status(*other)["state"], "READY")
        self.assertTrue(all(row["tenant"] == other[0] for row in self.q.events(*other)))
        self.assertNotIn(token, str(self.q.status(*self.key)))
        self.assertNotIn(token, str(self.q.events(*self.key)))

    def test_restart_and_duplicate_measurement_tick(self):
        self.q.init(*self.key, self.brief)
        self.assertTrue(self.q.schedule_measurement(*self.key, "baseline", self.now + 5))
        self.assertFalse(self.q.schedule_measurement(*self.key, "baseline", self.now + 5))
        with self.assertRaises(QueueError):
            self.q.schedule_measurement(*self.key, "baseline", self.now + 10)
        self.assertEqual(self.q.tick(*self.key)["measurements_due"], 0)
        self.now += 5
        self.assertEqual(self.reopen().tick(*self.key)["measurements_due"], 1)
        self.assertEqual(self.reopen().tick(*self.key)["measurements_due"], 0)
        self.assertEqual(self.q.status(*self.key)["measurements"][0]["state"], "DUE")
        self.assertEqual(sum(e["action"] == "MEASUREMENT_DUE" for e in self.q.events(*self.key)), 1)

    def test_process_exit_after_claim_and_restore_from_online_backup(self):
        self.q.init(*self.key, self.brief)
        worker = """
import os, sys
from src.seo.queue import CampaignQueue
q = CampaignQueue(sys.argv[1], clock=lambda: 100)
claim = q.claim('tenant-a', 'camp-a', 'child-process', lease_seconds=3)
os._exit(19 if claim and claim['station'] == 1 else 20)
"""
        child = subprocess.run([sys.executable, "-c", worker, str(self.path)], capture_output=True,
                               timeout=10, cwd=Path(__file__).resolve().parents[2])
        self.assertEqual(child.returncode, 19, child.stderr)
        self.now += 4
        recovered = self.reopen().claim(*self.key, "after-crash")
        self.assertEqual(recovered["attempt"], 2)
        self.q.complete(*self.key, recovered["token"], "recovery-session", "a" * 64)

        backup_path = self.path.with_name("restored.db")
        source = sqlite3.connect(self.path)
        target = sqlite3.connect(backup_path)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        restored = CampaignQueue(backup_path, clock=lambda: self.now)
        self.assertEqual(restored.status(*self.key), self.q.status(*self.key))
        self.assertEqual(restored.events(*self.key), self.q.events(*self.key))
        self.assertEqual(restored.claim(*self.key, "restored-worker")["station"], 2)

    def test_schema_version_and_append_only_events(self):
        self.q.init(*self.key, self.brief)
        db = sqlite3.connect(self.path)
        try:
            for sql in ("UPDATE seo_event SET detail=NULL", "DELETE FROM seo_event"):
                with self.assertRaises(sqlite3.IntegrityError), db:
                    db.execute(sql)
            with db:
                db.execute("UPDATE seo_queue_schema SET version=99")
            with self.assertRaises(QueueError):
                self.reopen()
        finally:
            db.close()

    def test_operator_resolution_fenced_idempotent_preserves_retry_ceiling(self):
        self.q.init(*self.key, self.brief)
        version = self.q.status(*self.key)["brief_sha256"]
        claim = self.claim()
        self.q.fail(*self.key, claim["token"], "AUTH")
        packet = dict(station=1, attempt=1, resolution_id="a" * 64, actor="local-principal",
                      reason="Renewed read grant", input_version=version, evidence_sha256="b" * 64,
                      outcome="FIX_CONFIRMED")
        for changed in ({"input_version": "0" * 64}, {"attempt": 2}, {"outcome": "NOT_EXECUTED"}):
            with self.subTest(changed=changed), self.assertRaises(QueueError):
                self.q.resolve(*self.key, **(packet | changed))
        decision = self.q.resolve(*self.key, **packet)
        self.assertEqual(self.claim()["attempt"], 2)
        self.assertEqual(self.reopen().resolve(*self.key, **packet), decision)
        with self.assertRaises(QueueError):
            self.q.resolve(*self.key, **(packet | {"reason": "changed"}))
        with self.assertRaises(QueueError):
            self.q.complete(*self.key, claim["token"], "stale", "d" * 64)
        self.now += 301
        final = self.claim()
        self.q.fail(*self.key, final["token"], "DATA")
        with self.assertRaisesRegex(QueueError, "budget exhausted"):
            self.q.resolve(*self.key, **(packet | {"attempt": 3, "resolution_id": "c" * 64}))
        self.assertEqual(self.q.status(*self.key)["jobs"][0]["attempt"], 3)
        self.assertEqual(sum(e["action"] == "OPERATOR_RESOLUTION" for e in self.q.events(*self.key)), 1)

    def test_uncertain_action_needs_proof_and_does_not_reexecute_after_success(self):
        self.q.init(*self.key, self.brief)
        c = self.claim()
        self.q.fail(*self.key, c["token"], "UNCERTAIN")
        packet = dict(station=1, attempt=1, resolution_id="a" * 64, actor="operator",
                      reason="Provider confirms absence", input_version=self.q.status(*self.key)["brief_sha256"],
                      evidence_sha256="b" * 64, outcome="NOT_EXECUTED")
        with self.assertRaises(QueueError):
            self.q.resolve(*self.key, **(packet | {"outcome": "FIX_CONFIRMED"}))
        self.q.resolve(*self.key, **packet)
        c = self.claim()
        self.q.fail(*self.key, c["token"], "UNCERTAIN")
        completed = packet | dict(attempt=2, resolution_id="c" * 64, reason="Provider receipt reviewed",
                                  outcome="EXECUTED", session_id="existing-output", artifact_sha256="d" * 64)
        self.q.resolve(*self.key, **completed)
        self.q.resolve(*self.key, **completed)
        self.assertEqual(self.claim()["station"], 2)
        self.assertEqual(self.q.status(*self.key)["jobs"][0]["session_id"], "existing-output")


if __name__ == "__main__":
    unittest.main()
