import unittest
from pathlib import Path

from src.seo.content import content_digest, draft_changes, load_rule_registry, map_queries, review_content


class QueryResearchTests(unittest.TestCase):
    def test_unsupported_volume_and_ambiguity(self):
        row = {"query": "Lịch khám", "source": "synthetic brief", "intent_candidates": ["local", "transactional"]}
        mapped = map_queries([row, {**row, "query": "lịch  khám"}])["query_map"]
        self.assertEqual(len(mapped), 1)
        self.assertEqual(mapped[0]["intent"], "REVIEW")
        self.assertIsNone(mapped[0]["search_volume"])
        with self.assertRaises(ValueError):
            map_queries([{**row, "search_volume": 100}])

    def test_reject_conflict_and_preserve_segment(self):
        row = {"query": "Giờ mở cửa", "locale": "vi-VN", "intent_candidates": ["local"], "source": "test.csv"}
        with self.assertRaises(ValueError):
            map_queries([row, {**row, "intent_candidates": ["navigational"]}])
        self.assertEqual(len(map_queries([row, {**row, "locale": "vi-US"}])["query_map"]), 2)
        with self.assertRaises(ValueError):
            map_queries([{**row, "source": " "}])

    def test_real_zero_with_period_and_basis(self):
        row = {"query": "ABC", "source": "sample export", "locale": "vi-VN",
               "intent_candidates": [], "search_volume": 0, "volume_source": "fixture",
               "period_start": "2026-12-01", "period_end": "2026-12-02"}
        result = map_queries([row])["query_map"][0]
        self.assertEqual(result["search_volume"], 0)
        self.assertEqual(result["intent"], "REVIEW")
        with self.assertRaises(ValueError):
            map_queries([{**row, "period_end": "2026-11-30"}])


class EditorialTests(unittest.TestCase):
    draft = {"tenant": "demo", "asset": "sample", "author": "writer", "claims": [
        {"text": "Consultation hours are 9–12.", "source_id": "schedule"}]}
    sources = {"schedule": {"tenant": "demo", "asset": "sample", "reference": "fixture/schedule#hours",
                            "verified_statements": ["Consultation hours are 9–12."]}}

    def test_unverified_statement_or_other_tenant(self):
        for source in ({}, {"schedule": {**self.sources["schedule"], "tenant": "other"}},
                       {"schedule": {**self.sources["schedule"], "verified_statements": []}}):
            self.assertEqual(review_content(self.draft, source, asset_domain="general")["status"], "REJECTED")

    def test_free_text_cannot_bypass_claim_checks(self):
        with self.assertRaises(ValueError):
            review_content({**self.draft, "body": "unchecked body"}, self.sources, asset_domain="general")
        bad_claim = {**self.draft["claims"][0], "title": "unchecked heading"}
        with self.assertRaises(ValueError):
            review_content({**self.draft, "claims": [bad_claim]}, self.sources, asset_domain="general")

    def test_clinical_review_bound_to_version_and_independent(self):
        result = review_content(self.draft, self.sources, asset_domain="medical")
        self.assertEqual(result["status"], "REVIEW_REQUIRED")
        receipt = {"decision": "APPROVED", "role": "clinical_reviewer", "reviewer": "doctor",
                   "draft_sha256": content_digest(self.draft)}
        for override in ({"reviewer": "Writer "}, {"draft_sha256": "stale"}, {"role": "writer"}):
            self.assertEqual(review_content(self.draft, self.sources, asset_domain="medical",
                                           clinical_review={**receipt, **override})["status"], "REVIEW_REQUIRED")
        result = review_content(self.draft, self.sources, asset_domain="medical", clinical_review=receipt)
        self.assertEqual(result["status"], "READY_FOR_EDITORIAL_REVIEW")
        self.assertFalse(result["publish_allowed"])
        self.assertEqual(review_content({**self.draft, "claims": []}, {}, asset_domain="general")["status"], "REJECTED")

    def test_proposal_keeps_evidence_and_rule_location(self):
        finding = {"code": "REDIRECT_LOOP", "url": "https://fixture.invalid/a", "evidence": ["/a", "/b", "/a"]}
        proposal = draft_changes([finding])
        self.assertFalse(proposal["publish_allowed"])
        change = proposal["changes"][0]
        self.assertEqual(change["before"], finding["evidence"])
        self.assertEqual(change["rule"], "W-009")
        with self.assertRaises(ValueError):
            draft_changes([{**finding, "evidence": ""}])

    def test_all_index_entries_point_to_original_handbook(self):
        registry = load_rule_registry()
        self.assertEqual(len(registry), 141)
        self.assertEqual(registry["W-001"]["priority"], "P0")
        self.assertIn("#L129", registry["W-001"]["source"])
        self.assertEqual({code.split("-")[0] for code in registry}, {"A", "W", "C", "AAPP", "G", "V", "VW", "D"})

    def test_project_skill_mirror(self):
        root = Path(__file__).resolve().parents[2]
        skill = Path("skills/seo-web-operations/SKILL.md")
        self.assertEqual((root / ".agents" / skill).read_bytes(), (root / ".claude" / skill).read_bytes())
