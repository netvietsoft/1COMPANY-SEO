import csv
import tempfile
import unittest
from pathlib import Path

from src.seo.appointments import CONTRACT, FIELDS, import_appointments


class WeeklyAppointmentImport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "cohorts.csv"
        self.params = dict(tenant="sample", campaign="sample-1", asset="sample-site", source="aggregate",
                           service="demo", start="2026-11-02", end="2026-11-09", as_of="2026-11-30")
        base = dict(definition=CONTRACT, tenant_id="sample", campaign_id="sample-1",
                    asset_id="sample-site", source="aggregate", source_kind="authorized-export",
                    timezone="Asia/Ho_Chi_Minh", channel="organic-search", service="demo", as_of="2026-11-30")
        self.rows = [dict(base, week_start="2026-11-02", confirmed="10", attended="5"),
                     dict(base, week_start="2026-11-09", confirmed="2", attended="1")]

    def read(self, rows, fields=FIELDS):
        with self.file.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        return import_appointments(self.file, **self.params)

    def test_attribution_and_duplicates(self):
        report = self.read(self.rows + self.rows[:1])
        self.assertEqual(report["totals"], {"confirmed": 12, "attended": 6, "attendance_rate": .5})
        self.assertEqual(report["duplicates_ignored"], 1)
        self.assertEqual(report["interpretation"], "OBSERVATION_ONLY")

    def test_missing_week_or_unknown_attendance(self):
        self.assertIsNone(self.read(self.rows[:1])["totals"]["confirmed"])
        self.rows[0]["attended"] = "UNKNOWN"
        report = self.read(self.rows)
        self.assertIsNone(report["totals"]["attendance_rate"])
        self.assertEqual(report["totals"]["confirmed"], 12)

    def test_reject_extra_columns_scope_and_impossible_counts(self):
        with self.assertRaises(ValueError):
            self.read(self.rows, (*FIELDS, "patient_name"))
        for changed in ({"tenant_id": "other"}, {"week_start": "2026-11-04"}, {"channel": "paid"},
                        {"attended": "11"}, {"as_of": "2026-12-01"}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.read([dict(self.rows[0], **changed)])
        with self.assertRaises(ValueError):
            self.read(self.rows + [dict(self.rows[0], confirmed="9")])
