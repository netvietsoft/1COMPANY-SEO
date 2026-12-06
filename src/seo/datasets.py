"""Single-host private storage for scoped, immutable aggregate exports."""
import hashlib
import json
import re
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .appointments import import_appointments
from .fixture import plain_path, store_location
from .metrics import MAX_BYTES, import_metrics


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}", value):
        raise ValueError("Invalid campaign, asset or dataset identifier")
    return value


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def campaign_dir(store, tenant, campaign):
    key = [identifier(tenant), identifier(campaign)]
    folder = plain_path(store_location(store) / "campaigns" / digest(canonical(key)))
    folder.mkdir(parents=True, exist_ok=True)
    return folder


DDL = (
    """CREATE TABLE IF NOT EXISTS dataset (
        dataset_id TEXT NOT NULL, version INTEGER NOT NULL, asset TEXT NOT NULL, kind TEXT NOT NULL,
        source TEXT NOT NULL, raw_hash TEXT NOT NULL, parsed_hash TEXT NOT NULL,
        raw BLOB NOT NULL, parsed BLOB NOT NULL, params BLOB NOT NULL, registered_at TEXT NOT NULL,
        PRIMARY KEY (dataset_id, version), UNIQUE(dataset_id, raw_hash, parsed_hash))""",
    "CREATE TABLE IF NOT EXISTS manifest (id INTEGER PRIMARY KEY CHECK(id=1), bytes BLOB NOT NULL)",
    "CREATE TABLE IF NOT EXISTS report (hash TEXT PRIMARY KEY, bytes BLOB NOT NULL)",
    """CREATE TABLE IF NOT EXISTS reading (
        measurement TEXT PRIMARY KEY, state TEXT NOT NULL, result BLOB NOT NULL)""",
)


@contextmanager
def registry(store, tenant, campaign, *, create=False, write=False):
    folder = campaign_dir(store, tenant, campaign)
    db_path = folder / "registry.sqlite3"
    for suffix in ("", "-wal", "-shm", "-journal"):
        plain_path(folder / ("registry.sqlite3" + suffix))
    if not create and not db_path.is_file():
        raise ValueError("Scope has no registered inputs")
    mode = "rwc" if create else ("rw" if write else "ro")
    with closing(sqlite3.connect(db_path.as_uri() + "?mode=" + mode, timeout=10,
                                isolation_level=None, uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN IMMEDIATE" if write or create else "BEGIN")
        if create:
            for statement in DDL:
                db.execute(statement)
        yield db
        db.commit()


def _parse(raw, kind, tenant, campaign, asset, params):
    # Both the parser and the persisted artifact must see the exact same bytes.
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "aggregate.csv"
        path.write_bytes(raw)
        if kind == "metrics":
            return import_metrics(path, tenant, campaign, params["start"], params["end"],
                                  asset_id=asset, source_kind=params["source_kind"],
                                  expected_source=params["source"])
        if kind == "appointments":
            return import_appointments(path, tenant=tenant, campaign=campaign, asset=asset, **params)
    raise ValueError("Unsupported aggregate contract")


def register_dataset(store, tenant, campaign, asset, dataset, kind, path, *, source, start, end,
                     service=None, as_of=None, source_kind="authorized-export"):
    for item in (tenant, campaign, asset, dataset, source):
        identifier(item)
    with plain_path(Path(path).absolute()).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Input exceeds aggregate export limit")
    params = {"source": source, "start": start, "end": end}
    if kind == "appointments":
        params.update(service=identifier(service), as_of=as_of)
        if source_kind != "authorized-export":
            raise ValueError("Appointment contract expects an authorized aggregate export")
    elif service is not None or as_of is not None:
        raise ValueError("Service and cut-off apply only to an appointment export")
    else:
        params["source_kind"] = source_kind
    snapshot = canonical(_parse(raw, kind, tenant, campaign, asset, params))
    raw_hash, parsed_hash = digest(raw), digest(snapshot)
    with registry(store, tenant, campaign, create=True, write=True) as db:
        last = db.execute("SELECT * FROM dataset WHERE dataset_id=? ORDER BY version DESC LIMIT 1",
                          (dataset,)).fetchone()
        if last and (last["asset"], last["kind"], last["source"],
                     json.loads(last["params"]).get("service"), json.loads(last["parsed"])["source_kind"]
                     ) != (asset, kind, source, service, source_kind):
            raise ValueError("Dataset identity belongs to another asset, service, contract or source")
        same = db.execute("SELECT version FROM dataset WHERE dataset_id=? AND raw_hash=? AND parsed_hash=?",
                          (dataset, raw_hash, parsed_hash)).fetchone()
        version = same[0] if same else (last["version"] + 1 if last else 1)
        if not same:
            db.execute("INSERT INTO dataset VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       (dataset, version, asset, kind, source, raw_hash, parsed_hash, raw, snapshot,
                        canonical(params), now()))
    return load_dataset(store, tenant, campaign, asset, dataset, version)[0]


def load_dataset(store, tenant, campaign, asset, dataset, version):
    if type(version) is not int or version < 1:
        raise ValueError("Pinned dataset version must be a positive integer")
    with registry(store, tenant, campaign) as db:
        item = db.execute("SELECT * FROM dataset WHERE dataset_id=? AND version=? AND asset=?",
                          (identifier(dataset), version, identifier(asset))).fetchone()
    if item is None:
        raise ValueError("Dataset version unavailable in this scope")
    raw, parsed = item["raw"], item["parsed"]
    if digest(raw) != item["raw_hash"] or digest(parsed) != item["parsed_hash"]:
        raise ValueError("Dataset evidence digest mismatch")
    params = json.loads(item["params"])
    snapshot = _parse(raw, item["kind"], tenant, campaign, asset, params)
    if canonical(snapshot) != parsed:
        raise ValueError("Stored aggregate differs from replay of original bytes")
    raw_id = item["raw_hash"]
    descriptor = dict(tenant_id=tenant, campaign_id=campaign, asset_id=asset, dataset_id=dataset,
                      dataset_version=version, supersedes=version-1 if version > 1 else None,
                      definition=snapshot.get("definition") or snapshot["schema_version"],
                      kind=item["kind"], source=item["source"], source_kind=snapshot["source_kind"],
                      period_start=params["start"], period_end=params["end"], timezone=snapshot["timezone"],
                      collected_at=snapshot.get("collected_at", snapshot.get("as_of")),
                      registered_at=item["registered_at"], raw_artifact_id="sha256:" + raw_id,
                      raw_sha256=raw_id, parsed_sha256=item["parsed_hash"],
                      quality_flags=snapshot.get("quality", {}).get("warnings", []),
                      filter=snapshot.get("filter", snapshot.get("channel")))
    for dimension in ("currency", "locale"):
        if dimension in snapshot:
            descriptor[dimension] = snapshot[dimension]
    cohorts = snapshot.get("cohorts")
    if cohorts and "followup_days" in cohorts[0]:
        descriptor["followup_days"] = cohorts[0]["followup_days"]
        if any(row["maturity"] != "MATURE" for row in cohorts):
            descriptor["quality_flags"].append("IMMATURE_COHORT")
    if "missing_weeks" in snapshot and snapshot["missing_weeks"]:
        descriptor["quality_flags"].append("MISSING_WEEKS")
    if "service" in params:
        descriptor["service"] = params["service"]
    return descriptor, snapshot
