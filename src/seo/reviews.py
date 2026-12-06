"""Exact-content editorial QA against an operator-pinned asset and source register.

The draft format is plain text. Each displayable field must be present in full in
a source's verified statements. A positive result is an editorial handoff only.
"""
from datetime import datetime

from .content import content_digest, required_text, review_content


def _list(value, name):
    if not isinstance(value, list):
        raise ValueError(f"Expected list for {name}")
    return value


def _instant(value):
    instant = datetime.fromisoformat(required_text(value, "reviewed_at"))
    if instant.tzinfo is None:
        raise ValueError("Review time needs a timezone")
    return instant


def final_fields(draft):
    """Yield the exact text and its position in the complete publishable object."""
    if not isinstance(draft, dict) or set(draft) != {
        "tenant_id", "asset_id", "author", "title", "body", "cta", "tables", "captions"
    }:
        raise ValueError("Invalid final draft schema")
    yield "title", required_text(draft["title"], "title")
    if not _list(draft["body"], "body"):
        raise ValueError("Empty article body")
    for index, text in enumerate(draft["body"]):
        yield f"body/{index}", required_text(text, "body text")
    yield "cta", required_text(draft["cta"], "cta")
    for index, table in enumerate(_list(draft["tables"], "tables")):
        for row, cells in enumerate(_list(table, "table")):
            for col, cell in enumerate(_list(cells, "row")):
                yield f"tables/{index}/{row}/{col}", required_text(cell, "table cell")
    for index, text in enumerate(_list(draft["captions"], "captions")):
        yield f"captions/{index}", required_text(text, "caption")


def review_final(asset, draft, source_registry, *, reviewer_identity, reviewer_run_id,
                 reviewed_at, clinical_receipt=None):
    """Asset classification, reviewer roster and receipts come from the pinned manifest."""
    review_time = _instant(reviewed_at)
    reviewer = required_text(reviewer_identity, "reviewer identity")
    run = required_text(reviewer_run_id, "reviewer run")
    fields = list(final_fields(draft))
    scope = (required_text(asset["tenant_id"], "tenant"), required_text(asset["asset_id"], "asset"))
    for item in (draft, source_registry):
        if (item.get("tenant_id"), item.get("asset_id")) != scope:
            raise ValueError("Editorial input outside asset scope")
    author = required_text(draft["author"], "author")
    if reviewer.casefold() == author.casefold():
        raise ValueError("Final reviewer must differ from the author")
    domain = asset["classification"]
    if domain not in {"medical", "general"}:
        raise ValueError("Unknown registered asset classification")
    registry_version = required_text(source_registry["version"], "source registry version")
    sources = source_registry["sources"]
    if not isinstance(sources, dict):
        raise ValueError("Invalid source register")
    citations = {}
    for key, item in sorted(sources.items()):
        required_text(key, "source ID")
        if (item["tenant"], item["asset"]) != scope:
            raise ValueError("Source outside asset scope")
        required_text(item["reference"], "source locator")
        for statement in _list(item["verified_statements"], "verified statements"):
            citations.setdefault(required_text(statement, "source statement"), key)
    annotated = [{"text": text, "source_id": citations.get(text)} for _, text in fields]
    structured = dict(tenant=scope[0], asset=scope[1], author=author, claims=annotated)
    draft_hash = content_digest(draft)
    registry_hash = content_digest(source_registry)
    binding = {"tenant_id": scope[0], "asset_id": scope[1], "payload_hash": draft_hash,
               "asset_version": content_digest(asset), "source_registry_sha256": registry_hash}
    clinical = None
    if clinical_receipt is not None:
        approved = _list(asset["clinical_reviewers"], "registered reviewers")
        doctor = required_text(clinical_receipt.get("reviewer_identity"), "clinical reviewer")
        if (all(clinical_receipt.get(k) == v for k, v in binding.items())
                and clinical_receipt.get("decision") == "APPROVED"
                and clinical_receipt.get("role") == "clinical_reviewer"
                and doctor in approved and doctor.casefold() != author.casefold()
                and required_text(clinical_receipt.get("reviewer_run_id"), "clinical review run") != run
                and _instant(clinical_receipt.get("reviewed_at")) <= review_time):
            clinical = {"role": "clinical_reviewer", "decision": "APPROVED", "reviewer": doctor,
                        "draft_sha256": content_digest(structured)}
    result = review_content(structured, sources, asset_domain=domain, clinical_review=clinical)
    return {**binding, "schema_version": 1, "source_registry_version": registry_version,
            "checks": [{"field": ref, "source_id": entry["source_id"]}
                       for (ref, _), entry in zip(fields, annotated)],
            "clinical_receipt_sha256": content_digest(clinical_receipt) if clinical else None,
            "reviewer_identity": reviewer, "reviewer_run_id": run, "reviewed_at": reviewed_at,
            "decision": result["status"], "reasons": result["issues"],
            "validity_scope": "editorial_only", "publish_allowed": False}


def verify_review(receipt, asset, draft, source_registry, *, clinical_receipt=None):
    expected = review_final(asset, draft, source_registry, reviewer_identity=receipt["reviewer_identity"],
                            reviewer_run_id=receipt["reviewer_run_id"], reviewed_at=receipt["reviewed_at"],
                            clinical_receipt=clinical_receipt)
    if content_digest(receipt) != content_digest(expected):
        raise ValueError("Review receipt does not match current draft, evidence or asset")
    return expected
