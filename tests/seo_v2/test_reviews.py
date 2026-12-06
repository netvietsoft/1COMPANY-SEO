import copy
import unittest

from src.seo.content import content_digest
from src.seo.reviews import review_final, verify_review


class FinalEditorialTests(unittest.TestCase):
    def setUp(self):
        scope = dict(tenant_id="demo", asset_id="example.invalid")
        self.asset = {**scope, "classification": "medical", "clinical_reviewers": ["fixture-doctor"]}
        self.draft = {**scope, "author": "writer", "title": "Example title", "body": ["Example fact."],
                      "cta": "Call us", "tables": [[["Example cell"]]], "captions": ["Example caption"]}
        source = {"tenant": "demo", "asset": "example.invalid", "reference": "synthetic-source.txt#line-4",
                  "verified_statements": ["Example title", "Example fact.", "Call us", "Example cell", "Example caption"]}
        self.registry = {**scope, "version": "v1", "sources": {"synthetic": source}}
        self.review = dict(reviewer_identity="editor", reviewer_run_id="r1", reviewed_at="2026-12-06T10:00:00Z")
        self.clinical = {**scope, "role": "clinical_reviewer", "decision": "APPROVED",
                         "reviewer_identity": "fixture-doctor", "reviewer_run_id": "clinical1",
                         "reviewed_at": "2026-12-06T09:00:00Z", "payload_hash": content_digest(self.draft),
                         "asset_version": content_digest(self.asset), "source_registry_sha256": content_digest(self.registry)}

    def test_all_final_text_is_checked_by_position(self):
        for key, value in (("title", "Unknown"), ("body", ["Unknown"]), ("cta", "Unknown"),
                           ("tables", [[["Unknown"]]]), ("captions", ["Unknown"])):
            with self.subTest(key=key):
                bad = {**self.draft, key: value}
                result = review_final(self.asset, bad, self.registry, **self.review)
                self.assertEqual(result["decision"], "REJECTED")
                self.assertFalse(result["publish_allowed"])
                self.assertTrue(any(c["field"].startswith(key) and c["source_id"] is None for c in result["checks"]))

    def test_doctor_and_trust_classification(self):
        self.assertEqual(review_final(self.asset, self.draft, self.registry, **self.review)["decision"], "REVIEW_REQUIRED")
        for change in ({"reviewer_identity": "random"}, {"tenant_id": "other"}, {"source_registry_sha256": "stale"}):
            receipt = review_final(self.asset, self.draft, self.registry, clinical_receipt={**self.clinical, **change}, **self.review)
            self.assertEqual(receipt["decision"], "REVIEW_REQUIRED")
        with self.assertRaisesRegex(ValueError, "schema"):
            review_final(self.asset, {**self.draft, "classification": "general"}, self.registry, **self.review)
        with self.assertRaisesRegex(ValueError, "scope"):
            review_final(self.asset, self.draft, {**self.registry, "tenant_id": "other"}, **self.review)
        with self.assertRaisesRegex(ValueError, "differ"):
            review_final(self.asset, self.draft, self.registry, **{**self.review, "reviewer_identity": "WRITER"})

    def test_replay_requires_pinned_final_bytes_and_registry(self):
        receipt = review_final(self.asset, self.draft, self.registry, clinical_receipt=self.clinical, **self.review)
        self.assertEqual(receipt["decision"], "READY_FOR_EDITORIAL_REVIEW")
        verify_review(receipt, self.asset, self.draft, self.registry, clinical_receipt=self.clinical)
        modified = copy.deepcopy(self.draft)
        modified["captions"].append("Example caption")
        for draft, registry in ((modified, self.registry), (self.draft, {**self.registry, "version": "v2"})):
            with self.assertRaisesRegex(ValueError, "does not match"):
                verify_review(receipt, self.asset, draft, registry, clinical_receipt=self.clinical)
