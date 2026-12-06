"""Exercise the regular CLI against explicitly synthetic, non-demo campaign exports."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.seo.datasets import load_dataset, registry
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

    def export(self, *, changed=False, later=False):
        data = (FIXTURE/"metrics.csv").read_text(encoding="utf-8").replace(
            ",demo,web-pilot,fixture-site,", f",{self.tenant},{self.campaign},{self.asset},")
        if changed:
            data = data.replace("FINAL,20,5,", "FINAL,20,4,")
        start, end = "2026-12-01", "2026-12-02"
        if later:
            data = data.replace("2026-12-", "2027-01-")
            start, end = "2027-01-01", "2027-01-02"
        csv = self.store/"export.csv"
        csv.write_text(data, encoding="utf-8")
        return self.command("dataset-register", "--kind", "metrics", "--file", str(csv),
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
        next_version = self.export(later=True)["dataset_version"]
        reading = self.command("campaign-tick", "--measurement-version", str(next_version))["reading"]
        self.assertEqual(reading["reason"], "OBSERVATION_ONLY")
        self.assertEqual(reading, self.command("campaign-tick")["reading"])
        self.assertEqual(reading["dataset"]["source_kind"], "fixture")
        with registry(self.store, self.tenant, self.campaign, write=True) as db:
            db.execute("UPDATE reading SET result=?", (b'{"state":"MEASURED","totals":{"clicks":999}}',))
        self.assertIn("dataset replay", self.command("campaign-verify", ok=False)["error"])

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
