"""Offline six-station worker. The pinned fixtures are the only input capability."""
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import uuid
from contextlib import closing
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from .crawl import audit_site
from .content import draft_changes, map_queries
from .metrics import import_metrics
from .policy import expected_fixture_decision, fixture_policy_check, verify_fixture_policy
from .queue import CampaignQueue
from . import snapshots

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "seo-v2"
ROLES = ROOT / "infra" / "studio-daemon" / "studio-roles.config.json"
TENANT, CAMPAIGN = "demo", "web-pilot"
DIGEST = re.compile("[0-9a-f]{64}")
VERSION = 1


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()


def plain_path(path):
    # A user-selected private, local directory is the OS trust boundary.
    for part in (path, *path.parents):
        if part.is_symlink() or (hasattr(part, "is_junction") and part.is_junction()):
            raise ValueError("Linked paths are outside the fixture scope")
    return path


def store_location(path):
    base = plain_path(Path(path).absolute()).resolve()
    if base.is_relative_to(ROOT) and not base.is_relative_to(ROOT / ".tmp"):
        raise ValueError("Inside the repository use .tmp/ for generated artifacts")
    if str(base).startswith(("\\\\", "//")):
        raise ValueError("Use a local filesystem for the SQLite store")
    return base


def storage(path):
    base = store_location(path)
    base.mkdir(parents=True, exist_ok=True)
    for name in ("queue.sqlite3", "queue.sqlite3-wal", "queue.sqlite3-shm", "queue.sqlite3-journal"):
        plain_path(base / name)
    artifacts = plain_path(base / "artifacts" / TENANT / CAMPAIGN)
    artifacts.mkdir(parents=True, exist_ok=True)
    return base, artifacts


def fixture_inputs(root=ROOT):
    fixture = root / FIXTURE.relative_to(ROOT)
    brief = json.loads(plain_path(fixture / "brief.json").read_text(encoding="utf-8"))
    if (brief["tenant_id"], brief["campaign_id"], brief["asset_id"], brief["source_kind"],
        brief["platform"], brief["external_budget"], brief["scope"]) != (
            TENANT, CAMPAIGN, "fixture-site", "fixture", "web", 0,
            ["read_fixture", "prepare_local_draft"]):
        raise ValueError("Unsupported fixture scope")
    config = json.loads(plain_path(root / ROLES.relative_to(ROOT)).read_text(encoding="utf-8"))
    roles = {r["station"]: r["id"] for r in config["roles"]}
    routers = [roles[f"Station-{n}"] for n in range(1, 7)]
    if len(set(routers)) != 6:
        raise ValueError("Expected six distinct SEO routers")
    hashes = {}
    for path in sorted(fixture.rglob("*")):
        if plain_path(path).is_file():
            if path.stat().st_size > 4 * 1024 * 1024 or len(hashes) >= 256:
                raise ValueError("Fixture input exceeds the offline budget")
            hashes[path.relative_to(fixture).as_posix()] = sha(path.read_bytes())
    return brief, routers, sha(encode({"input_files": hashes, "routers": routers, "version": VERSION}))


def station_output(n, brief, prior, root):
    fixture = root / FIXTURE.relative_to(ROOT)
    if n == 1:
        return {key: brief[key] for key in ("goal", "scope", "external_budget", "period_start", "period_end")}
    if n == 2:
        return map_queries(brief["queries"])
    if n == 3:
        return audit_site(fixture / "site")
    if n == 4:
        return {**draft_changes(prior[2]["output"]["findings"], rule_root=root),
                "release_gate": expected_fixture_decision()}
    if n == 5:
        return import_metrics(fixture / "metrics.csv", tenant=TENANT, campaign=CAMPAIGN,
                              start_date=brief["period_start"], end_date=brief["period_end"])
    if n == 6:
        return {"reviewed": [sha(encode(p)) for p in prior], "verdict": "FIXTURE_VERIFIED",
                "review_kind": "deterministic_replay", "business_outcome": "UNKNOWN",
                "external_cost": 0}
    raise ValueError("Unknown station")


def build_report(n, session, routers, inputs_hash, prior, brief, root=ROOT):
    if not isinstance(session, str) or not re.fullmatch(r"fixture-[0-9a-f]{32}", session):
        raise ValueError(f"Invalid session ID at S{n}")
    return {
        "schema_version": VERSION, "source_kind": "fixture", "tenant_id": TENANT,
        "campaign_id": CAMPAIGN, "asset_id": brief["asset_id"], "station": n,
        "router": routers[n - 1], "session_id": session, "inputs_sha256": inputs_hash,
        "previous_sha256": sha(encode(prior[-1])) if prior else None,
        "output": station_output(n, brief, prior, root),
    }


def verified_prefix(queue, artifacts, inputs, root=ROOT):
    brief, routers, inputs_hash = inputs
    prior = []
    status = queue.status(TENANT, CAMPAIGN)
    jobs = status["jobs"]
    for job in jobs:
        if job["state"] != "SUCCEEDED":
            continue
        n, digest = job["station"], job["artifact_sha256"]
        if n != len(prior) + 1 or not DIGEST.fullmatch(digest or ""):
            raise ValueError("Invalid station sequence or digest")
        path = plain_path(artifacts / f"{digest}.json")
        with path.open("rb") as source:
            data = source.read(4 * 1024 * 1024 + 1)
        if len(data) > 4 * 1024 * 1024:
            raise ValueError(f"Artifact exceeds size limit at S{n}")
        if sha(data) != digest:
            raise ValueError(f"Modified artifact at S{n}")
        report = json.loads(data)
        if encode(report) != data or any(p["session_id"] == job["session_id"] for p in prior):
            raise ValueError(f"Invalid encoding or duplicate session at S{n}")
        expected = build_report(n, job["session_id"], routers, inputs_hash, prior, brief, root)
        if data != encode(expected):
            raise ValueError(f"Evidence or provenance mismatch at S{n}")
        if n == 4 and verify_fixture_policy(policy_path(Path(queue.path).parent)) != report["output"]["release_gate"]:
            raise ValueError("Approval ledger differs from S4 release gate")
        if n == 5:
            followups = [m for m in status["measurements"] if m["measurement"] == "fixture-followup"]
            if (len(followups) != 1 or followups[0]["due_at"] != measurement_due(brief)
                    or followups[0]["state"] not in {"SCHEDULED", "DUE"}):
                raise ValueError("Measurement schedule differs from S5")
        prior.append(report)
    return prior


def save_report(artifacts, report):
    data = encode(report)
    digest = sha(data)
    dest = plain_path(artifacts / f"{digest}.json")
    # Each attempt has a new session. Commit the pointer only after durable write.
    with dest.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return digest


def measurement_due(brief):
    due = date.fromisoformat(brief["period_end"]) + timedelta(days=7)
    return datetime.combine(due, time.min, tzinfo=timezone.utc).timestamp()


def policy_path(base):
    for suffix in ("", "-wal", "-shm", "-journal"):
        plain_path(base / ("fixture-policy.sqlite3" + suffix))
    return base / "fixture-policy.sqlite3"


def snapshot(source, destination):
    """Build and verify a self-contained fixture snapshot before exposing it."""
    base, artifacts = storage(source)
    dest = store_location(destination)
    if dest.exists() or dest.is_relative_to(base) or base.is_relative_to(dest):
        raise ValueError("Snapshot needs a new destination outside the source store")
    manifest = execute("verify", base)
    input_root = base / "inputs" if (base / "manifest.json").is_file() else ROOT
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staging, copied = storage(Path(tmp) / "snapshot")
        for name in ("queue.sqlite3", "fixture-policy.sqlite3"):
            uri = plain_path(base / name).as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as original, closing(sqlite3.connect(staging / name)) as replica:
                original.backup(replica)
        for digest in manifest["station_hashes"]:
            shutil.copyfile(plain_path(artifacts / f"{digest}.json"), copied / f"{digest}.json")
        snapshots.seal(staging, input_root, manifest["station_hashes"], VERSION)
        if execute("verify", staging) != manifest:
            raise ValueError("Restored campaign differs from verified snapshot")
        # Reserve the destination name exclusively to prevent concurrent replacement.
        dest.mkdir()
        staging.rename(dest / "store")
    return {"snapshot_store": str(dest / "store"), "verdict": manifest["verdict"],
            "station_hashes": manifest["station_hashes"]}


def execute(action, path):
    db = store_location(path) / "queue.sqlite3"
    if action in {"status", "verify", "tick"} and not db.exists():
        raise ValueError("No campaign at this location; run fixture first")
    base, artifacts = storage(path)
    archive = snapshots.open_snapshot(base, VERSION)
    if archive and action not in {"verify", "status"}:
        raise ValueError("Sealed snapshot only supports status and verification")
    input_root = base / "inputs" if archive else ROOT
    queue = CampaignQueue(db)
    if action in {"tick", "status"}:
        if action == "tick":
            queue.tick(TENANT, CAMPAIGN)
        status = queue.status(TENANT, CAMPAIGN)
        return {"queue_state": status["state"], "evidence_verification": "NOT_RUN",
                "measurements": status["measurements"],
                "jobs": [{key: j.get(key) for key in ("station", "state", "attempt", "artifact_sha256")}
                         for j in status["jobs"]]}
    inputs = fixture_inputs(input_root)
    brief, routers, inputs_hash = inputs
    if action in {"step", "fixture"}:
        queue.init(TENANT, CAMPAIGN, {**brief, "inputs_sha256": inputs_hash})
    if action == "fixture":
        # Each fixture station gets a fresh process. The database survives exits.
        for _ in range(6):
            result = subprocess.run([sys.executable, str(ROOT / "scripts" / "seo-v2.py"),
                                     "step", "--store", str(base)],
                                    capture_output=True, timeout=90)
            if result.returncode:
                raise ValueError(result.stderr.decode("utf-8", errors="replace").strip())
            if not json.loads(result.stdout)["worked"]:
                break
        action = "verify"
    if action == "step":
        session = "fixture-" + uuid.uuid4().hex
        claim = queue.claim(TENANT, CAMPAIGN, session)
        if not claim:
            return {"worked": False, "state": queue.status(TENANT, CAMPAIGN)["state"]}
        try:
            prior = verified_prefix(queue, artifacts, inputs)
            n = claim["station"]
            if len(prior) + 1 != n:
                raise ValueError("Unverified dependency")
            report = build_report(n, session, routers, inputs_hash, prior, brief)
            if n == 4:
                # This fixture cannot grant approvals. Exercise the real local gate.
                decision = fixture_policy_check(policy_path(base))
                if decision != report["output"]["release_gate"]:
                    raise ValueError("Unapproved change must be denied")
            if n == 5:
                queue.schedule_measurement(TENANT, CAMPAIGN, "fixture-followup", measurement_due(brief))
            digest = save_report(artifacts, report)
            queue.complete(TENANT, CAMPAIGN, claim["token"], session, digest)
        except (ValueError, OSError, KeyError):
            queue.fail(TENANT, CAMPAIGN, claim["token"], "INVALID_OUTPUT")
            raise
        return {"worked": True, "station": n, "artifact_sha256": digest}
    status = queue.status(TENANT, CAMPAIGN)
    if action != "verify":
        raise ValueError("Unknown action")
    reports = verified_prefix(queue, artifacts, inputs, input_root)
    if len(reports) != 6 or status["state"] != "REPORTS_VERIFIED":
        raise ValueError(f"Incomplete campaign: {len(reports)} of 6 verified, state {status['state']}")
    hashes = [sha(encode(r)) for r in reports]
    if archive and (archive["station_hashes"] != hashes or any(
            archive["databases"][name] != snapshots.database_state(base / name) for name in snapshots.DBS)):
        raise ValueError("Snapshot database or artifact inventory differs")
    return {**reports[-1]["output"], "stations": len(reports), "source_kind": "fixture",
            "station_hashes": hashes}
