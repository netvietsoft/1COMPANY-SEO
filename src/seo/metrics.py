"""Read one normalized, aggregate organic-web CSV. No credentials or network I/O.

The caller supplies an authorized tenant, campaign and asset. The CSV has one
UTC day per row, using one source, locale, currency and metric definition. A
source that uses another attribution rule must produce a separate contract.
This importer validates declared scope, not the provider's authenticity.
"""

import csv
import hashlib
import io
import re
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path


SCHEMA = 'web-organic-daily-v1'
METRICS = (
    'impressions', 'clicks', 'conversions', 'gross_revenue_minor',
    'refunds_minor', 'variable_cost_minor', 'seo_cost_minor',
)
COLUMNS = (
    'definition', 'tenant_id', 'campaign_id', 'asset_id', 'source_kind', 'source',
    'locale', 'timezone', 'currency', 'date', 'collected_at', 'finality', *METRICS,
)
STRATUM = ('source', 'locale', 'timezone', 'currency')
MISSING = {'UNKNOWN', 'SUPPRESSED', 'DELAYED', 'NOT_APPLICABLE', 'PERMISSION_DENIED'}
MAX_BYTES = 4 * 1024 * 1024
MAX_DAYS = 3660


def _date(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        raise ValueError('expected an ISO date in YYYY-MM-DD format')
    return date.fromisoformat(value)


def _identifier(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,95}', value)


def _quantity(value):
    if value == '':
        return 'MISSING'
    if value in MISSING:
        return value
    if not re.fullmatch(r'(?:0|[1-9][0-9]{0,17})', value):
        raise ValueError('metric must be a nonnegative integer or a supported missing reason')
    return int(value)


def _collected_at(value, day):
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', value):
        raise ValueError('collected_at requires a UTC timestamp ending with Z')
    timestamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if timestamp.date() < day:
        raise ValueError('collection precedes the metric day')
    return timestamp


def _difference(first, second):
    return None if first is None or second is None else first - second


def import_metrics(csv_path, tenant, campaign, start_date, end_date, *,
                   asset_id='fixture-site', source_kind='fixture', expected_source=None):
    """Return a deterministic JSON-compatible snapshot. Reject mixed scopes/strata.

    Source amounts are integer minor currency units. Gross revenue is organic
    paid order value excluding VAT, before refunds. Conversions count paid orders.
    Costs are positive. A missing day or value makes the associated period total
    unknown. The CTR fraction is calculated from the period clicks/impressions.
    An authorized export caller must explicitly select source_kind and source ID.
    """
    if not all(_identifier(value) for value in (tenant, campaign, asset_id)):
        raise ValueError('invalid requested scope')
    if source_kind not in {'fixture', 'authorized-export'}:
        raise ValueError('unsupported source kind')
    if expected_source is not None and not _identifier(expected_source):
        raise ValueError('invalid requested source')
    if source_kind == 'authorized-export' and expected_source is None:
        raise ValueError('authorized export requires expected_source')
    start, end = _date(start_date), _date(end_date)
    days = (end - start).days + 1
    if not 1 <= days <= MAX_DAYS:
        raise ValueError('invalid or oversized reporting period')
    path = Path(csv_path)
    if not path.is_file():
        raise ValueError('missing CSV input')
    with path.open('rb') as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('CSV exceeds size limit')

    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    entries = {}
    stratum = None
    duplicates = 0
    try:
        if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(COLUMNS):
            raise ValueError('CSV schema mismatch')
        for row in reader:
            if None in row or None in row.values():
                raise ValueError('malformed row width')
            for key, expected in (
                ('tenant_id', tenant), ('campaign_id', campaign), ('asset_id', asset_id),
                ('source_kind', source_kind), ('definition', SCHEMA),
            ):
                if row[key] != expected:
                    raise ValueError(f'{key} mismatch')
            if not _identifier(row['source']) or (expected_source and expected_source != row['source']):
                raise ValueError('unexpected source identifier')
            if not re.fullmatch(r'[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', row['locale']):
                raise ValueError('invalid locale')
            if row['timezone'] != 'UTC' or row['currency'] not in {'VND', 'USD', 'EUR'}:
                raise ValueError('unsupported timezone or currency for this contract')
            dimensions = tuple(row[field] for field in STRATUM)
            if stratum is not None and dimensions != stratum:
                raise ValueError('incompatible source, locale, timezone or currency')
            stratum = dimensions
            day = _date(row['date'])
            if not start <= day <= end:
                raise ValueError('metric day outside requested period')
            timestamp = _collected_at(row['collected_at'], day)
            finality = row['finality']
            if finality not in {'FINAL', 'PROVISIONAL'}:
                raise ValueError('invalid finality')
            if finality == 'FINAL' and timestamp.date() <= day:
                raise ValueError('cannot finalize an incomplete UTC day')
            values = {field: _quantity(row[field]) for field in METRICS}
            clicks, impressions = values['clicks'], values['impressions']
            if isinstance(clicks, int) and isinstance(impressions, int) and clicks > impressions:
                raise ValueError('clicks exceed impressions for this contract')
            record = (values, finality, timestamp)
            if day in entries:
                if record != entries[day]:
                    raise ValueError('conflicting rows for the same source and day')
                duplicates += 1
            else:
                entries[day] = record
    except (csv.Error, ValueError) as error:
        raise ValueError(f'CSV line {reader.line_num}: {error}') from error
    if not entries:
        raise ValueError('no metric records')

    missing_days = [str(start + timedelta(days=i)) for i in range(days)
                    if start + timedelta(days=i) not in entries]
    totals = {}
    missing_reasons = {}
    for field in METRICS:
        amounts = [values[field] for values, _, _ in entries.values()]
        reasons = Counter(value for value in amounts if isinstance(value, str))
        if reasons:
            missing_reasons[field] = dict(reasons)
        totals[field] = None if reasons or missing_days else sum(amounts)
    clicks, impressions = totals['clicks'], totals['impressions']
    totals['ctr'] = clicks / impressions if clicks is not None and impressions else None
    net = _difference(totals['gross_revenue_minor'], totals['refunds_minor'])
    contribution = _difference(net, totals['variable_cost_minor'])
    totals.update(net_revenue_minor=net, contribution_before_seo_cost_minor=contribution,
                  contribution_after_seo_cost_minor=_difference(contribution, totals['seo_cost_minor']))
    provisional = sorted(str(day) for day, (_, flag, _) in entries.items() if flag == 'PROVISIONAL')
    warnings = []
    if missing_days:
        warnings.append('MISSING_DAYS')
    if missing_reasons:
        warnings.append('UNKNOWN_VALUES')
    if any('DELAYED' in reasons for reasons in missing_reasons.values()):
        warnings.append('DELAYED_DATA')
    if provisional:
        warnings.append('PROVISIONAL_DATA')
    return {
        'schema_version': SCHEMA, 'tenant_id': tenant, 'campaign_id': campaign,
        'asset_id': asset_id, 'source_kind': source_kind, **dict(zip(STRATUM, stratum)),
        'source_sha256': hashlib.sha256(raw).hexdigest(), 'period_start': start_date,
        'period_end': end_date, 'granularity': 'day', 'filter': 'organic-search',
        'collected_at': max(stamp for _, _, stamp in entries.values()).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'quality': {'unique_rows': len(entries), 'duplicates_ignored': duplicates,
                    'expected_days': days, 'missing_days': missing_days,
                    'missing_reasons': missing_reasons, 'provisional_days': provisional,
                    'warnings': warnings},
        'totals': totals, 'interpretation': 'OBSERVATION_ONLY',
    }
