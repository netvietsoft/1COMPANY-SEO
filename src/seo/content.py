"""Traceable query maps, read-only change proposals and structured claim checks."""
import hashlib
import json
import re
import unicodedata
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "Docs" / "Knowledge" / "SEO_ERROR_REGISTER.md"
HANDBOOK = ROOT / "Task Learning" / "So_tay_141_loi_SEO_ASO_Game_Video.txt"
RULE_ROW = re.compile(
    r"^\| \[([A-Z]+-\d{3})\]\(\.\./\.\./Task%20Learning/"
    r"So_tay_141_loi_SEO_ASO_Game_Video\.txt#L(\d+)\) \| (P[012]) \| (.+?) \|$"
)
INTENTS = {"informational", "navigational", "commercial", "transactional", "local"}


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing or invalid {field}")
    return value.strip()


def load_rule_registry(*, root=None):
    """Resolve the published index to the original handbook; detect shifted anchors."""
    source = HANDBOOK if root is None else root / HANDBOOK.relative_to(ROOT)
    index = INDEX if root is None else root / INDEX.relative_to(ROOT)
    handbook = source.read_text(encoding="utf-8-sig").splitlines()
    rules = {}
    for line in index.read_text(encoding="utf-8-sig").splitlines():
        match = RULE_ROW.fullmatch(line)
        if not match:
            continue
        code, anchor, priority, title = match.groups()
        location = int(anchor) - 1
        if code in rules or not 0 <= location < len(handbook):
            raise ValueError(f"Duplicate rule or invalid anchor: {code}")
        if not handbook[location].startswith(f"{code} [{priority}] "):
            raise ValueError(f"Handbook and index disagree on {code}")
        rules[code] = {"priority": priority, "title": title,
                       "source": f"{HANDBOOK.relative_to(ROOT).as_posix()}#L{anchor}"}
    if len(rules) != 141:
        raise ValueError("The V2 rule index must resolve all 141 source records")
    return rules


def map_queries(rows):
    """Map analyst-supplied intent candidates, preserving ambiguity and missing volume."""
    if not isinstance(rows, list):
        raise ValueError("Expected a list of query observations")
    mapped = {}
    for row in rows:
        query = required_text(row.get("query"), "query")
        source = required_text(row.get("source"), "source")
        locale = required_text(row.get("locale", "und"), "locale")
        choices = row.get("intent_candidates", [])
        if not isinstance(choices, list) or any(not isinstance(c, str) or c not in INTENTS for c in choices):
            raise ValueError("Unrecognized intent candidate")
        choices = sorted(set(choices))
        volume = row.get("search_volume")
        volume_basis = None
        if volume is not None:
            if type(volume) is not int or volume < 0:
                raise ValueError("Search volume must be a nonnegative count")
            if locale == "und":
                raise ValueError("A volume estimate needs a market locale")
            volume_basis = {k: required_text(row.get(k), k) for k in ("volume_source", "period_start", "period_end")}
            if date.fromisoformat(volume_basis["period_start"]) > date.fromisoformat(volume_basis["period_end"]):
                raise ValueError("Invalid volume period")
        item = {"query": query, "locale": locale, "source": source,
                "intent_candidates": choices, "intent": choices[0] if len(choices) == 1 else "REVIEW",
                "search_volume": volume, "volume_basis": volume_basis}
        normalized = " ".join(unicodedata.normalize("NFC", query).casefold().split())
        key = (normalized, locale.casefold(), source)
        if key in mapped:
            if {k: v for k, v in item.items() if k != "query"} != {k: v for k, v in mapped[key].items() if k != "query"}:
                raise ValueError("Conflicting duplicate query observation")
        else:
            mapped[key] = item
    return {"skill": "seo-web-operations", "query_map": list(mapped.values())}


# Remediation is conditional on page intent. A canonical difference may be deliberate.
PROPOSALS = {
    "NOINDEX_ON_INTENDED_INDEXABLE": ("W-001", "Align the robots directive with the documented indexing intent."),
    "ROBOTS_BLOCKS_NOINDEX_VERIFICATION": ("W-003", "Review crawl access with the owner of the exclusion policy."),
    "CANONICAL_TARGET_DIFFERS": ("W-004", "Confirm the preferred URL and compare its content before changing canonical."),
    "REDIRECT_LOOP": ("W-009", "Map the affected URLs to the intended reachable destination and retest the chain."),
    "REDIRECT_TARGET_BLOCKED": ("W-009", "Verify the intended destination against the authorized origin."),
    "SITEMAP_LOCATION_INVALID": ("W-006", "Review the sitemap entry against the authorized URL inventory."),
    "SITEMAP_INVALID_OR_UNSUPPORTED": ("W-006", "Validate the captured sitemap format and the entries it declares."),
    "SITEMAP_OUT_OF_SCOPE": ("W-006", "Confirm the declared sitemap with the asset owner."),
    "RENDERED_SNAPSHOT_DIFFERS": ("W-012", "Compare the two captured versions and verify the intended crawler-visible content."),
}


def draft_changes(findings, *, rule_root=None):
    rules = load_rule_registry(root=rule_root)
    changes = []
    for finding in findings:
        code = required_text(finding.get("code"), "finding code")
        url = required_text(finding.get("url"), "finding URL")
        evidence = finding.get("evidence")
        if not evidence:
            raise ValueError("A proposal needs S3 evidence")
        rule, change = PROPOSALS.get(code, (None, "Inspect the recorded observation and confirm the desired page behavior."))
        changes.append({"reason": code, "url": url, "source_station": 3, "before": evidence,
                        "proposed_action": change, "rule": rule,
                        "rule_source": rules[rule]["source"] if rule else None})
    return {"status": "DRAFT_ONLY", "skill": "seo-web-operations", "publish_allowed": False, "changes": changes,
            "verification": "Repeat the same audit after a separately authorized change.",
            "rollback": "Discard the proposal; this function does not edit source pages."}


def content_digest(draft):
    payload = json.dumps(draft, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def review_content(draft, sources, *, asset_domain, clinical_review=None):
    """Check a structured claim list against trusted inputs supplied by the reviewer.

    The source register contains exact statements already checked by a reviewer.
    The caller supplies asset classification and authenticated review receipts.
    This gate cannot verify a reference on the web or authenticate a doctor.
    """
    if asset_domain not in {"general", "medical"}:
        raise ValueError("Unknown asset classification")
    if not isinstance(draft, dict) or set(draft) != {"tenant", "asset", "author", "claims"}:
        raise ValueError("Expected a structured draft with tenant, asset, author and claims")
    if not isinstance(sources, dict) or not isinstance(draft.get("claims"), list):
        raise ValueError("Expected source register and claim list")
    identity = {key: required_text(draft.get(key), key) for key in ("tenant", "asset", "author")}
    issues = []
    claims = draft["claims"]
    if not claims:
        issues.append("EMPTY_DRAFT")
    for i, claim in enumerate(claims):
        if not isinstance(claim, dict) or "text" not in claim or set(claim) - {"text", "source_id"}:
            raise ValueError("Expected a structured claim with text and an optional source ID")
        text = required_text(claim.get("text"), "claim text")
        source_id = required_text(claim.get("source_id"), "source id") if claim.get("source_id") else None
        entry = sources.get(source_id)
        if not isinstance(entry, dict) or entry.get("tenant") != identity["tenant"] or entry.get("asset") != identity["asset"]:
            issues.append(f"UNSUPPORTED_CLAIM:{i}")
            continue
        statements = entry.get("verified_statements")
        if (not isinstance(statements, list) or text not in statements
                or not isinstance(entry.get("reference"), str) or not entry["reference"].strip()):
            issues.append(f"UNSUPPORTED_CLAIM:{i}")
    digest = content_digest(draft)
    if asset_domain == "medical":
        receipt = clinical_review or {}
        reviewer = receipt.get("reviewer")
        if (receipt.get("role") != "clinical_reviewer" or receipt.get("decision") != "APPROVED"
                or receipt.get("draft_sha256") != digest or not isinstance(reviewer, str)
                or not reviewer.strip() or reviewer.strip().casefold() == identity["author"].casefold()):
            issues.append("CLINICAL_REVIEW_REQUIRED")
    status = "READY_FOR_EDITORIAL_REVIEW"
    if issues:
        status = "REVIEW_REQUIRED" if issues == ["CLINICAL_REVIEW_REQUIRED"] else "REJECTED"
    return {"status": status, "issues": issues, "draft_sha256": digest, "publish_allowed": False}
