import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

from src.seo.metrics import COLUMNS, import_metrics


FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures' / 'seo-v2' / 'metrics.csv'
SCOPE = dict(tenant='demo', campaign='web-pilot', start_date='2026-12-01', end_date='2026-12-02')


class MetricImportTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.csv_path = Path(self.directory.name) / 'aggregate.csv'
        with FIXTURE.open(encoding='utf-8', newline='') as handle:
            self.rows = list(csv.DictReader(handle))

    def write_rows(self, rows):
        with self.csv_path.open('w', encoding='utf-8', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)

    def read(self, **kwargs):
        return import_metrics(self.csv_path, **{**SCOPE, **kwargs})

    def test_fixture_totals_and_evidence(self):
        report = import_metrics(FIXTURE, **SCOPE)
        self.assertEqual(report['totals'], dict(
            impressions=300, clicks=30, ctr=0.1, conversions=3, gross_revenue_minor=900000,
            refunds_minor=100000, variable_cost_minor=300000, seo_cost_minor=50000,
            net_revenue_minor=800000, contribution_before_seo_cost_minor=500000,
            contribution_after_seo_cost_minor=450000,
        ))
        self.assertEqual(report['interpretation'], 'OBSERVATION_ONLY')
        self.assertEqual(report['source_sha256'], hashlib.sha256(FIXTURE.read_bytes()).hexdigest())
        self.assertEqual(report['source_kind'], 'fixture')
        self.assertEqual(report['quality']['warnings'], [])

    def test_identical_row_and_reimport_are_idempotent(self):
        self.write_rows([*self.rows, self.rows[0]])
        result = self.read()
        self.assertEqual(result, self.read())
        self.assertEqual(result['quality']['unique_rows'], 2)
        self.assertEqual(result['quality']['duplicates_ignored'], 1)
        self.assertEqual(result['totals']['clicks'], 30)

    def test_duplicate_conflicts_reject_entire_import(self):
        self.write_rows([*self.rows, {**self.rows[0], 'refunds_minor': '3'}])
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            self.read()

    def test_rejects_wrong_scope_or_definition(self):
        for key in ['tenant_id', 'campaign_id', 'asset_id', 'source_kind', 'definition']:
            with self.subTest(key=key):
                self.write_rows([self.rows[0], {**self.rows[1], key: 'wrong'}])
                with self.assertRaisesRegex(ValueError, key):
                    self.read()

    def test_mixed_strata_cannot_be_combined(self):
        for key, value in [('locale', 'en-US'), ('source', 'another-source'), ('currency', 'USD')]:
            with self.subTest(key=key):
                self.write_rows([self.rows[0], {**self.rows[1], key: value}])
                with self.assertRaisesRegex(ValueError, 'incompatible'):
                    self.read()

    def test_common_missing_reasons_and_zero(self):
        self.write_rows([{**row, 'impressions': '0', 'clicks': '0', 'conversions': '',
                          'refunds_minor': 'DELAYED', 'finality': 'PROVISIONAL'} for row in self.rows])
        report = self.read()
        totals = report['totals']
        self.assertEqual(totals['clicks'], 0)
        for key in ['conversions', 'ctr', 'refunds_minor', 'contribution_after_seo_cost_minor']:
            self.assertIsNone(totals[key])
        self.assertEqual(report['quality']['missing_reasons']['conversions'], {'MISSING': 2})
        self.assertEqual(report['quality']['missing_reasons']['refunds_minor'], {'DELAYED': 2})
        self.assertIn('PROVISIONAL_DATA', report['quality']['warnings'])
        self.assertIn('DELAYED_DATA', report['quality']['warnings'])

    def test_partial_coverage_is_not_a_period_total(self):
        self.write_rows(self.rows[:1])
        report = self.read()
        self.assertEqual(report['quality']['missing_days'], ['2026-12-02'])
        self.assertEqual(report['quality']['warnings'], ['MISSING_DAYS'])
        self.assertTrue(all(value is None for value in report['totals'].values()))

    def test_rejects_invalid_date_units_and_provenance(self):
        for key, value in [('date', '2026-02-30'), ('date', '2026-12-03'), ('date', '20261201'),
                           ('impressions', '-1'), ('clicks', '1e3'), ('clicks', '99999'),
                           ('seo_cost_minor', '0.5'), ('timezone', 'local'), ('currency', '???'),
                           ('locale', ''), ('collected_at', ''), ('collected_at', '2026-11-30T11:33:11Z'),
                           ('collected_at', '2026-12-01T12:00:00Z'), ('finality', '')]:
            with self.subTest(key=key, value=value):
                self.write_rows([{**self.rows[0], key: value}])
                with self.assertRaises(ValueError):
                    self.read()

    def test_request_and_csv_contract(self):
        self.write_rows(self.rows)
        for overrides in [dict(start_date='2026-12-03'), dict(tenant=''),
                          dict(source_kind='authorized-export'), dict(expected_source='other')]:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.read(**overrides)
        rows = self.csv_path.read_text(encoding='utf-8').splitlines()
        for data in [rows[0], rows[0]+',clicks\n'+rows[1], rows[0]+'\n'+rows[1]+',extra',
                     rows[0]+'\n'+rows[1].rsplit(',',1)[0], rows[0]+'\n"unterminated']:
            with self.subTest(data=data[-20:]):
                self.csv_path.write_text(data, encoding='utf-8')
                with self.assertRaises(ValueError):
                    self.read()

    def test_authorized_export_requires_explicit_scope_and_property(self):
        self.write_rows([{**r, 'source_kind':'authorized-export', 'asset_id':'example',
                          'source':'organic-export'} for r in self.rows])
        report = self.read(source_kind='authorized-export', asset_id='example', expected_source='organic-export')
        self.assertEqual(report['source_kind'], 'authorized-export')
        self.assertEqual(report['totals']['net_revenue_minor'], 800000)
