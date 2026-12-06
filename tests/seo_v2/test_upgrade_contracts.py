import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.seo import appointments, snapshots
from src.seo.datasets import campaign_dir, canonical
from src.seo.fixture import ROOT, execute, snapshot
from src.seo.policy import Change, PolicyError, PolicyLedger


class UpgradeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_overrun_receipt_fences_new_and_already_reserved_spending(self):
        db = PolicyLedger(self.root / "policy.sqlite", clock=lambda: 10)
        change = Change("test", "pilot", "web", "paid", "listing", "1" * 64, "v1")
        db.set_budget("test", "pilot", "VND", 100, operator="owner")
        for request in ("a", "b", "c"):
            db.approve(change, request, approver="owner", max_cost=10, expires=200, rollback_ref="ref")
        for request in ("a", "b"):
            db.reserve(change, request, request, 10)
        db.simulate(change, "a", "a")
        for _ in range(2):
            result = db.reconcile(change, "a", "a", actual=11, receipt="verified-01", operator="owner")
            self.assertEqual((result["state"], result["excess"]), ("COST_OVERRUN", 1))
        self.assertEqual(db.balance("test", "pilot")["spent"], 11)
        with self.assertRaisesRegex(PolicyError, "blocked"):
            db.reserve(change, "c", "c", 1)
        with self.assertRaisesRegex(PolicyError, "blocked"):
            db.simulate(change, "b", "b", actual=5)

    def test_reviewed_campaign_to_idempotent_simulated_release(self):
        sample = ROOT / "examples" / "seo-campaign"
        scope = ["--store", str(self.root), "--tenant", "sample-store", "--campaign", "december"]
        def run(action, *options, ok=True):
            proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "seo-v2.py"),
                                   action, *scope, *map(str, options)], capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 0 if ok else 1, proc.stderr)
            return json.loads(proc.stdout if ok else proc.stderr)
        run("dataset-register", "--file", sample / "organic.csv", "--kind", "metrics", "--source-kind", "fixture",
            "--asset", "sample.invalid", "--source", "sample-aggregate", "--dataset", "organic",
            "--start", "2026-12-01", "--end", "2026-12-01")
        run("campaign-init", "--manifest", sample / "brief.json")
        receipt = run("campaign-run")
        self.assertEqual(receipt["acceptance_status"], "READY_FOR_EDITORIAL_REVIEW")
        change = Change(**run("release-plan")["change"])
        folder = campaign_dir(self.root, change.tenant, change.campaign)
        target = dict(tenant_id=change.tenant, campaign_id=change.campaign, asset_id=change.asset,
                      asset_version=change.asset_version)
        (folder / "release-target.json").write_bytes(canonical(target))
        payload = self.root / "draft.json"
        payload.write_bytes(canonical(receipt["reports"][3]["output"]["draft"]))
        flags = ("--payload", payload, "--approval", "grant", "--request", "one", "--estimate", 0, "--actual", 0)
        run("release-simulate", *flags, ok=False)
        ledger = PolicyLedger(folder / "release-policy.sqlite3")
        ledger.set_budget(change.tenant, change.campaign, "VND", 0, operator="test-operator")
        ledger.approve(change, "grant", approver="test-operator", expires=4102444800, max_cost=0, rollback_ref="undo")
        result = run("release-simulate", *flags)
        self.assertFalse(result["provider_called"])
        self.assertEqual(result, run("release-simulate", *flags))
        (folder / "release-target.json").write_bytes(canonical({**target, "asset_version": "revised"}))
        self.assertIn("target version", run("release-simulate", *flags, ok=False)["error"])
        (folder / "release-target.json").write_bytes(canonical(target))
        payload.write_bytes(payload.read_bytes() + b" ")
        self.assertIn("Outbound bytes", run("release-simulate", *flags, ok=False)["error"])

    def test_appointment_request_window_and_denominators(self):
        path = self.root / "data.csv"
        params = dict(tenant="demo", campaign="test", asset="demo", source="crm", service="demo",
                      start="2026-10-05", end="2026-10-05", as_of="2026-11-01")
        row = dict(definition=appointments.REQUEST_CONTRACT, tenant_id="demo", campaign_id="test",
                   asset_id="demo", source="crm", source_kind="authorized-export", timezone="Asia/Ho_Chi_Minh",
                   channel="organic-search", service="demo", week_start=params["start"], as_of=params["as_of"],
                   requests=20, confirmed=8, attended=6, canceled=1, rescheduled=2, pending=4, followup_days=14)
        def read():
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, appointments.REQUEST_FIELDS)
                writer.writeheader()
                writer.writerow(row)
            return appointments.import_appointments(path, **params)
        result = read()
        self.assertEqual(result["totals"]["confirmation_rate"], 0.4)
        self.assertEqual(result["totals"]["attendance_rate"], 0.75)
        row["followup_days"] = 28
        result = read()
        self.assertEqual(result["cohorts"][0]["maturity"], "IMMATURE")
        self.assertIsNone(result["totals"]["confirmation_rate"])
        row.update(followup_days=14, requests="UNKNOWN")
        self.assertIsNone(read()["totals"]["confirmation_rate"])

    def test_supervised_resolution_when_ids_coincide_with_fixture(self):
        from src.seo import runtime
        from src.seo.datasets import digest, registry
        from src.seo.resolve import _verify_completed

        key = ("demo", "web-pilot")
        brief = json.loads((ROOT / "examples/seo-campaign/brief.json").read_text(encoding="utf-8"))
        brief.update(tenant_id=key[0], campaign_id=key[1], dataset=None, editorial=None)
        runtime.campaign_init(self.root, *key, brief)
        q = runtime.queue_for(self.root)
        job = q.claim(*key, "local-worker")
        request = {"store": str(self.root), "tenant": key[0], "campaign": key[1],
                   "station": 1, "attempt": job["attempt"]}
        raw = subprocess.run([sys.executable, "-m", "src.seo.runtime", "--local-worker"], cwd=ROOT,
                             input=canonical(request), capture_output=True, check=True, timeout=15).stdout
        checksum = digest(raw)
        with registry(self.root, *key, write=True) as db:
            db.execute("INSERT INTO report VALUES(?,?)", (checksum, raw))
        q.fail(*key, job["token"], "UNCERTAIN")
        _verify_completed(self.root, q, {"tenant": key[0], "campaign": key[1], "attempt": job["attempt"],
                                        "station": 1, "session_id": json.loads(raw)["worker_session_id"],
                                        "artifact_sha256": checksum})

    def test_sealed_snapshot_requires_source_version_and_frozen_inputs(self):
        store = self.root / "campaign"
        original = execute("fixture", store)
        restored = Path(snapshot(store, self.root / "backup")["snapshot_store"])
        self.assertEqual(execute("verify", restored), original)
        with patch.object(snapshots, "engine_version", return_value={"commit": "different"}):
            with self.assertRaisesRegex(ValueError, "Incompatible snapshot"):
                execute("verify", restored)
        sample = restored / "inputs" / snapshots.FIXTURES / "brief.json"
        backup = sample.read_bytes()
        sample.write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "inputs differ"):
            execute("verify", restored)
        sample.write_bytes(backup)
        (restored / "manifest.json").unlink()
        with self.assertRaisesRegex(ValueError, "snapshot manifest"):
            execute("verify", restored)
