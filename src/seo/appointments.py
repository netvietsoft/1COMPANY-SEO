"""Validate a normalized weekly aggregate of organic appointments for one service."""
import csv
import hashlib
import io
from datetime import date, timedelta
from pathlib import Path

from .metrics import MAX_BYTES, _date, _identifier, _quantity


FIELDS = ("definition", "tenant_id", "campaign_id", "asset_id", "source", "source_kind",
          "timezone", "channel", "service", "week_start", "as_of", "confirmed", "attended")
CONTRACT = "organic-appointments-weekly-v1"


def import_appointments(path, *, tenant, campaign, asset, source, service, start, end, as_of):
    """Count cohorts by confirmation week; follow-up visits are as of one common date."""
    for identifier in (tenant, campaign, asset, source, service):
        if not _identifier(identifier):
            raise ValueError("Expected an aggregate export with explicit scope IDs")
    first, last, cutoff = map(_date, (start, end, as_of))
    span = (last - first).days
    if first.weekday() != 0 or last.weekday() != 0 or not 0 <= span <= 52 * 7:
        raise ValueError("Supply inclusive week-start Mondays covering at most 53 weeks")
    if cutoff < last + timedelta(days=6):
        raise ValueError("The export cut-off must cover every requested week")
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Aggregate export exceeds size limit")
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if sorted(rows.fieldnames or []) != sorted(FIELDS):
        raise ValueError("Unexpected columns: use the aggregate appointment contract")
    expected = dict(definition=CONTRACT, tenant_id=tenant, campaign_id=campaign,
                    asset_id=asset, source=source, source_kind="authorized-export",
                    timezone="Asia/Ho_Chi_Minh", channel="organic-search", service=service,
                    as_of=as_of)
    weeks = {}
    duplicates = 0
    try:
        for row in rows:
            if None in row or None in row.values() or any(row[key] != val for key, val in expected.items()):
                raise ValueError("Row outside declared scope, attribution or cut-off")
            week = _date(row["week_start"])
            if week.weekday() != 0 or not first <= week <= last:
                raise ValueError("Week outside requested range")
            confirmed, attended = (_quantity(row[key]) for key in ("confirmed", "attended"))
            if isinstance(confirmed, int) and isinstance(attended, int) and attended > confirmed:
                raise ValueError("Attended count exceeds confirmed appointments in this cohort")
            counts = (confirmed, attended)
            if week in weeks:
                if weeks[week] != counts:
                    raise ValueError("Conflicting totals for one cohort")
                duplicates += 1
            weeks[week] = counts
    except (csv.Error, ValueError) as error:
        raise ValueError(f"Appointment export line {rows.line_num}: {error}") from error
    if not weeks:
        raise ValueError("No aggregate cohorts")
    expected_weeks = [first + timedelta(days=d) for d in range(0, span + 1, 7)]
    missing = [str(week) for week in expected_weeks if week not in weeks]
    totals = {}
    for index, name in enumerate(("confirmed", "attended")):
        values = [v[index] for v in weeks.values()]
        totals[name] = sum(values) if not missing and all(isinstance(v, int) for v in values) else None
    numerator, denominator = totals["attended"], totals["confirmed"]
    totals["attendance_rate"] = numerator / denominator if numerator is not None and denominator else None
    return {**expected, "period_start": start, "last_week_start": end,
            "source_sha256": hashlib.sha256(raw).hexdigest(), "unique_weeks": len(weeks),
            "duplicates_ignored": duplicates, "missing_weeks": missing,
            "cohorts": [{"week_start": str(w), "confirmed": c, "attended": a}
                        for w, (c, a) in sorted(weeks.items())],
            "totals": totals, "interpretation": "OBSERVATION_ONLY"}
