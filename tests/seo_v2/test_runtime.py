"""Exercise the regular CLI against explicitly synthetic, non-demo campaign exports."""
import json
import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.seo.datasets import load_dataset, registry
from src.seo.appointments import REQUEST_CONTRACT, REQUEST_FIELDS
from src.seo.metrics import METRICS
from src.seo.fixture import FIXTURE, ROOT
from src.seo.runtime import TOOLS, campaign_init, step


class SupervisedRuntimeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Path(tmp.name)
        self.tenant, self.campaign, self.asset = "synthetic-org", "synthetic-round", "sample.invalid"
        self.brief = dict(tenant_id=self.tenant, campaign_id=self.campaign, asset_id=self.asset,
                          owner="operator", goal="Test a synthetic organic export", platform="web",
                          allowed_tools=list(TOOLS), scope=["read_local", "draft_local"],
                          measurement_due_at="2026-01-01T00:00:00Z", queries=[], capture=None,
                          dataset=None, editorial=None)
        self.params = ["--store", str(self.store), "--tenant", self.tenant, "--campaign", self.campaign]

    def command(self, action, *flags, ok=True, scope=None):
        proc = subprocess.run([sys.executable, str(ROOT/"scripts"/"seo-v2.py"), action,
                               *(self.params if scope is None else scope), *flags],
                              capture_output=True, timeout=60)
        self.assertEqual(proc.returncode, 0 if ok else 1, proc.stderr)
        return json.loads(proc.stdout if ok else proc.stderr)

    def export(self, *, changed=False, later=False, zeros=False):
        data = (FIXTURE/"metrics.csv").read_text(encoding="utf-8").replace(
            ",demo,web-pilot,fixture-site,", f",{self.tenant},{self.campaign},{self.asset},")
        if changed:
            data = data.replace("FINAL,20,5,", "FINAL,20,4,")
        start, end = "2026-12-01", "2026-12-02"
        if later:
            data = data.replace("2026-12-", "2027-01-")
            start, end = "2027-01-01", "2027-01-02"
        path = self.store/"export.csv"
        if zeros:
            rows = csv.DictReader(io.StringIO(data))
            with path.open("w", encoding="utf-8", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=rows.fieldnames)
                writer.writeheader()
                for row in rows:
                    writer.writerow({**row, **dict.fromkeys(METRICS, 0)})
        else:
            path.write_text(data, encoding="utf-8")
        return self.command("dataset-register", "--kind", "metrics", "--file", str(path),
                            "--asset", self.asset, "--dataset", "web", "--source", "fixture-web-v1",
                            "--source-kind", "fixture", "--start", start, "--end", end)

    def test_cli_two_scopes_six_receipts_restart_and_measurement_consumer(self):
        baseline = self.export()
        self.assertEqual(baseline["dataset_version"], 1)
        self.assertEqual(baseline, self.export())
        self.assertEqual(self.export(changed=True)["supersedes"], 1)
        self.brief["dataset"] = {"id": "web", "version": 1}
        manifest = self.store/"brief.json"
        manifest.write_text(json.dumps(self.brief), encoding="utf-8")
        self.assertTrue(self.command("campaign-init", "--manifest", str(manifest))["created"])
        self.assertFalse(self.command("campaign-init", "--manifest", str(manifest))["created"])
        other = "other-synthetic-org"
        other_scope = [*self.params]
        other_scope[3] = other
        with self.assertRaisesRegex(ValueError, "registered inputs"):
            campaign_init(self.store, other, self.campaign, {**self.brief, "tenant_id": other})
        campaign_init(self.store, other, self.campaign, {**self.brief, "tenant_id": other, "dataset": None})
        self.assertEqual(self.command("campaign-tick", scope=other_scope)["queue_state"], "READY")
        self.assertEqual(self.command("campaign-step")["station"], 1)
        result = self.command("campaign-run")
        self.assertEqual(result["business_outcome"], "UNKNOWN")
        reports = result["reports"]
        self.assertEqual(len({r["worker_session_id"] for r in reports}), 6)
        self.assertTrue(all(r["provider"] == "local-python" and r["worker_pid"] > 0 for r in reports))
        self.assertTrue(all(r["attempt_id"] == 1 for r in reports))
        self.assertEqual(reports[4]["output"]["totals"]["clicks"], 30)
        for n in (0, 4, 5):
            self.assertEqual(reports[n]["output"]["dataset"], baseline)
        self.assertEqual(self.command("campaign-verify")["reports"], reports)
        self.assertEqual(self.command("campaign-status", scope=other_scope)["jobs"][0]["state"], "READY")
        self.assertEqual(self.command("campaign-tick")["reading"]["state"], "WAITING_DATA")
        self.assertIn("later comparable period", self.command("campaign-tick", "--measurement-version", "2", ok=False)["error"])
        next_version = self.export(later=True, zeros=True)["dataset_version"]
        reading = self.command("campaign-tick", "--measurement-version", str(next_version))["reading"]
        self.assertEqual(reading["reason"], "OBSERVATION_ONLY")
        self.assertEqual(reading["state"], "MEASURED")
        self.assertEqual(reading["totals"]["impressions"], 0)
        self.assertIsNone(reading["totals"]["ctr"])
        self.assertEqual(reading, self.command("campaign-tick")["reading"])
        self.assertEqual(reading["dataset"]["source_kind"], "fixture")
        with registry(self.store, self.tenant, self.campaign, write=True) as db:
            db.execute("UPDATE reading SET result=?", (b'{"state":"MEASURED","totals":{"clicks":999}}',))
        self.assertIn("dataset replay", self.command("campaign-verify", ok=False)["error"])

    def test_missing_and_immature_cohorts_wait_and_mature_zero_denominators_are_measured(self):
        def upload(week, cut_off, attended):
            path = self.store / "appointments.csv"
            row = dict(definition=REQUEST_CONTRACT, tenant_id=self.tenant, campaign_id=self.campaign,
                       asset_id=self.asset, source="synthetic-crm", source_kind="authorized-export",
                       timezone="Asia/Ho_Chi_Minh", channel="organic-search", service="sample",
                       week_start=week, as_of=cut_off, followup_days=7, requests=0, confirmed=0,
                       attended=attended, canceled=0, rescheduled=0, pending=0)
            with path.open("w", encoding="utf-8", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=REQUEST_FIELDS)
                writer.writeheader()
                writer.writerow(row)
            record = self.command("dataset-register", "--kind", "appointments", "--file", str(path),
                                  "--asset", self.asset, "--dataset", "appts", "--source", "synthetic-crm",
                                  "--start", week, "--end", week, "--service", "sample", "--as-of", cut_off)
            return str(record["dataset_version"])

        upload("2026-10-05", "2026-10-31", 0)
        self.brief["dataset"] = {"id": "appts", "version": 1}
        campaign_init(self.store, self.tenant, self.campaign, self.brief)
        self.command("campaign-run")
        for cut_off, attended in (("2026-11-08", 0), ("2026-11-30", "UNKNOWN")):
            version = upload("2026-11-02", cut_off, attended)
            self.assertEqual(self.command("campaign-tick", "--measurement-version", version)["reading"]["state"],
                             "WAITING_DATA")
        version = upload("2026-11-02", "2026-11-30", 0)
        final = self.command("campaign-tick", "--measurement-version", version)["reading"]
        self.assertEqual(final["state"], "MEASURED")
        self.assertEqual(final["totals"]["confirmed"], 0)
        self.assertIsNone(final["totals"]["attendance_rate"])
        self.assertIsNone(final["totals"]["confirmation_rate"])
        self.assertEqual(self.command("campaign-verify")["reading"], final)

    def test_mismatch_and_altered_raw_evidence_fail(self):
        row = self.export()
        with self.assertRaisesRegex(ValueError, "unavailable"):
            load_dataset(self.store, self.tenant, self.campaign, "other", "web", 1)
        with registry(self.store, self.tenant, self.campaign, write=True) as db:
            db.execute("UPDATE dataset SET raw=? WHERE dataset_id=? AND version=?", (b"wrong", "web", 1))
        with self.assertRaisesRegex(ValueError, "digest"):
            load_dataset(self.store, self.tenant, self.campaign, self.asset, "web", row["dataset_version"])
        with self.assertRaisesRegex(ValueError, "permission"):
            campaign_init(self.store, self.tenant, self.campaign, {**self.brief, "allowed_tools": ["publish"]})

    def test_ungiven_tool_blocks_before_dispatch(self):
        campaign_init(self.store, self.tenant, self.campaign, {**self.brief, "allowed_tools": ["research"]})
        with self.assertRaisesRegex(ValueError, "capability"):
            step(self.store, self.tenant, self.campaign)
        self.assertEqual(self.command("campaign-status")["jobs"][0]["last_error"], "POLICY")
