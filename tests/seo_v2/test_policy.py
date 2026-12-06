import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from threading import Barrier

from src.seo.policy import Change, PolicyError, PolicyLedger, fixture_policy_check, verify_fixture_policy


class PolicyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Path(directory.name) / "policy.sqlite3"
        self.now = 100
        self.ledger = PolicyLedger(self.db, clock=lambda: self.now)
        self.change = Change("t", "c", "site", "publish", "metadata", "a" * 64, "rev-1")
        self.ledger.set_budget("t", "c", "VND", 100, operator="owner")

    def grant(self, key="approval", *, change=None, maximum=100):
        self.ledger.approve(change or self.change, key, approver="owner", expires=105, max_cost=maximum,
                            rollback_ref="version/before")

    def test_t18_deny_all_actions_without_approval_including_free_write(self):
        for action in ["publish", "paid", "write"]:
            with self.subTest(action=action), self.assertRaises(PolicyError):
                self.ledger.reserve(replace(self.change, action=action), "absent", "key", 0)
        self.assertEqual(fixture_policy_check(self.db)["decision"], "DENIED")
        self.assertEqual(fixture_policy_check(self.db)["budget"]["cap"], 0)
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("""SELECT COUNT(*) FROM seo_policy_event
                               WHERE tenant='demo' AND campaign='web-pilot'
                               AND action='RESERVATION_DENIED' AND correlation='fixture-publish'""").fetchone()[0], 1)

    def test_fixture_verifier_does_not_recreate_or_repair_missing_or_altered_evidence(self):
        absent = self.db.with_name("absent.sqlite3")
        with self.assertRaises(PolicyError):
            verify_fixture_policy(absent)
        self.assertFalse(absent.exists())
        receipt = fixture_policy_check(self.db)
        self.assertEqual(verify_fixture_policy(self.db), receipt)
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("UPDATE seo_policy_denial SET estimate=4 WHERE tenant='demo'")
            db.commit()
        with self.assertRaisesRegex(PolicyError, "missing or altered"):
            verify_fixture_policy(self.db)
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT estimate FROM seo_policy_denial WHERE tenant='demo'").fetchone(), (4,))

    def test_t19_bind_all_fields_and_expiry(self):
        self.grant()
        for name, value in (("tenant", "x"), ("campaign", "x"), ("asset", "other"),
                            ("scope", "all"), ("payload_sha256", "b" * 64),
                            ("action", "write"), ("asset_version", "rev-2")):
            with self.subTest(field=name), self.assertRaises(PolicyError):
                self.ledger.reserve(replace(self.change, **{name: value}), "approval", "key", 50)
        self.ledger.reserve(self.change, "approval", "key", 60)
        self.now = 105
        with self.assertRaises(PolicyError):
            self.ledger.simulate(self.change, "approval", "key", actual=30)
        self.assertEqual(self.ledger.balance("t", "c")["available"], 100)

    def test_t20_concurrent_reservations_never_exceed_the_limit(self):
        grants = [f"g{i}" for i in range(8)]
        for key in grants:
            self.grant(key)
        barrier = Barrier(len(grants))

        def reserve(key):
            barrier.wait(timeout=10)
            try:
                return self.ledger.reserve(self.change, key, "req-" + key, 35)
            except PolicyError as error:
                return str(error)

        with ThreadPoolExecutor(max_workers=len(grants)) as pool:
            results = list(pool.map(reserve, grants))
        self.assertEqual(results.count("RESERVED"), 2)
        self.assertEqual(results.count("Campaign budget exceeded"), 6)
        self.assertEqual(self.ledger.balance("t", "c")["held"], 70)

    def test_reuse_same_request_is_idempotent_different_terms_are_denied(self):
        self.grant(maximum=30)
        self.grant(maximum=30)
        with self.assertRaises(PolicyError):
            self.ledger.reserve(self.change, "approval", "key", 31)
        for _ in range(2):
            self.assertEqual(self.ledger.reserve(self.change, "approval", "key", 29), "RESERVED")
        for key, amount in [("other", 29), ("key", 26)]:
            with self.assertRaises(PolicyError):
                self.ledger.reserve(self.change, "approval", key, amount)
        with self.assertRaises(PolicyError):
            self.ledger.simulate(self.change, "approval", "key", actual=30)
        receipt = self.ledger.simulate(self.change, "approval", "key", actual=22)
        self.assertEqual(self.ledger.simulate(self.change, "approval", "key", actual=22), receipt)
        self.assertEqual(self.ledger.balance("t", "c"), dict(cap=100, currency="VND", held=0, spent=22, available=78))
        reopened = PolicyLedger(self.db, clock=lambda: self.now)
        with self.assertRaises(PolicyError):
            reopened.reserve(self.change, "approval", "next-key", 0)
        self.assertEqual(reopened.balance("t", "c")["spent"], 22)

    def test_t47_revoked_between_reserve_and_release(self):
        self.grant()
        self.ledger.reserve(self.change, "approval", "key", 100)
        self.ledger.revoke("t", "c", "approval", operator="owner")
        self.assertEqual(self.ledger.balance("t", "c")["held"], 0)
        with self.assertRaises(PolicyError):
            self.ledger.simulate(self.change, "approval", "key", actual=100)
        with self.assertRaises(PolicyError):
            self.grant()

    def test_uncertain_result_holds_funds_until_reconciled_after_revocation(self):
        self.grant()
        self.ledger.reserve(self.change, "approval", "key", 90)
        self.assertEqual(self.ledger.simulate(self.change, "approval", "key")["state"], "RECONCILE")
        self.ledger.revoke("t", "c", "approval", operator="owner")
        self.now = 200
        self.assertEqual(self.ledger.balance("t", "c")["held"], 90)
        with self.assertRaises(PolicyError):
            self.ledger.simulate(self.change, "approval", "key", actual=75)
        for _ in range(2):
            receipt = self.ledger.reconcile(self.change, "approval", "key", actual=75,
                                            receipt="statement/001", operator="owner")
            self.assertEqual(receipt["state"], "SETTLED")
        with self.assertRaises(PolicyError):
            self.ledger.reconcile(self.change, "approval", "key", actual=0, receipt="other", operator="owner")
        self.assertEqual(self.ledger.balance("t", "c")["available"], 25)

    def test_receipt_cannot_charge_a_second_operation(self):
        for key in ["first", "second"]:
            self.grant(key)
            self.ledger.reserve(self.change, key, key, 50)
            self.ledger.simulate(self.change, key, key)
        result = self.ledger.reconcile(self.change, "first", "first", actual=1,
                                       receipt="provider/receipt", operator="owner")
        self.assertEqual(result["actual"], 1)
        for bad in (True, 1.0):
            with self.assertRaises(PolicyError):
                self.ledger.simulate(self.change, "first", "first", actual=bad)
        with self.assertRaisesRegex(PolicyError, "Receipt already attributed"):
            self.ledger.reconcile(self.change, "second", "second", actual=1,
                                  receipt="provider/receipt", operator="owner")
        self.assertEqual(self.ledger.balance("t", "c")["spent"], 1)
        self.assertEqual(self.ledger.balance("t", "c")["held"], 50)

    def test_type_bounds_and_currency(self):
        for bad in [True, 0.5, -1, 2**63, "50"]:
            with self.subTest(bad=bad), self.assertRaises(PolicyError):
                self.grant(maximum=bad)
        with self.assertRaises(PolicyError):
            self.ledger.set_budget("t", "c", "USD", 100, operator="owner")
        with self.assertRaises(PolicyError):
            self.ledger.balance("another-tenant", "c")

    def test_append_only_event_rollback_and_restore(self):
        self.grant()
        self.ledger.reserve(self.change, "approval", "key", 25)
        backup = self.db.with_name("copy.sqlite3")
        with closing(sqlite3.connect(self.db)) as db, closing(sqlite3.connect(backup)) as target:
            db.backup(target)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM seo_policy_event")
        restored = PolicyLedger(backup, clock=lambda: self.now)
        restored.simulate(self.change, "approval", "key", actual=22)
        self.assertEqual(restored.balance("t", "c")["spent"], 22)
        self.assertEqual(self.ledger.balance("t", "c")["held"], 25)
