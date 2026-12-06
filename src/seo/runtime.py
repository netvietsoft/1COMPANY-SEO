"""Supervised campaign runner for scoped local analytics and editorial tools."""
import csv
import json
import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .content import map_queries
from .appointments import CONTRACT as CONFIRMATION_COHORT, REQUEST_CONTRACT, REQUEST_COUNTS
from .metrics import METRICS, SCHEMA as WEB_DAILY
from .datasets import canonical, campaign_dir, digest, identifier, load_dataset, now, register_dataset, registry
from .fixture import ROOT, ROLES, plain_path, store_location
from .queue import CampaignQueue


ENGINE = "supervised-web-v1"
TOOLS = ("intake", "research", "audit", "draft", "measure", "review")
OBSERVED_FIELDS = {WEB_DAILY: METRICS, CONFIRMATION_COHORT: ("confirmed", "attended"),
                   REQUEST_CONTRACT: REQUEST_COUNTS}
SCOPE = {"read_local", "draft_local"}
ACTIONS = {"campaign-init", "campaign-step", "campaign-run", "campaign-tick", "campaign-status",
           "campaign-verify", "dataset-register"}
LIMIT = 4 * 1024 * 1024


def utc_timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Expected an explicit UTC timestamp")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() != timezone.utc.utcoffset(dt):
        raise ValueError("Expected an explicit UTC timestamp")
    return dt.timestamp()


def check_manifest(spec, tenant, campaign):
    required = {"tenant_id", "campaign_id", "asset_id", "owner", "goal", "platform", "scope",
                "allowed_tools", "measurement_due_at", "queries", "dataset", "capture", "editorial"}
    if not isinstance(spec, dict) or set(spec) != required:
        raise ValueError("Manifest fields differ from the supervised-web-v1 contract")
    if (spec["tenant_id"], spec["campaign_id"]) != (tenant, campaign) or spec["platform"] != "web":
        raise ValueError("Manifest scope or platform mismatch")
    for key in ("tenant_id", "campaign_id", "asset_id", "owner"):
        identifier(spec[key])
    if not isinstance(spec["goal"], str) or not spec["goal"].strip():
        raise ValueError("Campaign goal required")
    for key, permitted in (("allowed_tools", TOOLS), ("scope", SCOPE)):
        values = spec[key]
        if (not isinstance(values, list) or not values or not all(isinstance(v, str) for v in values)
                or len(values) != len(set(values)) or not set(values).issubset(permitted)):
            raise ValueError("Unrecognized or duplicate campaign permission")
    utc_timestamp(spec["measurement_due_at"])
    map_queries(spec["queries"])
    pin = spec["dataset"]
    if pin is not None:
        if not isinstance(pin, dict) or set(pin) != {"id", "version"} or type(pin["version"]) is not int or pin["version"] < 1:
            raise ValueError("Specify an exact dataset ID and positive version")
        identifier(pin["id"])
    capture = spec["capture"]
    if capture is not None and not is_hash(capture):
        raise ValueError("Expected an immutable capture ID")
    editorial = spec["editorial"]
    if editorial is not None:
        expected = {"asset", "draft", "source_registry", "clinical_receipt"}
        if not isinstance(editorial, dict) or set(editorial) != expected:
            raise ValueError("Invalid editorial inputs")
        if (editorial["asset"]["tenant_id"], editorial["asset"]["asset_id"]) != (tenant, spec["asset_id"]):
            raise ValueError("Editorial asset outside campaign scope")
    return spec


def is_hash(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def queue_for(store, *, create=False):
    base = store_location(store)
    db = plain_path(base / "queue.sqlite3")
    for suffix in ("-wal", "-shm", "-journal"):
        plain_path(base / ("queue.sqlite3" + suffix))
    if not create and not db.is_file():
        raise ValueError("Campaign queue unavailable")
    return CampaignQueue(db)


def read_manifest(store, tenant, campaign):
    with registry(store, tenant, campaign) as db:
        row = db.execute("SELECT bytes FROM manifest WHERE id=1").fetchone()
    if not row:
        raise ValueError("Campaign has no pinned manifest")
    manifest = json.loads(row[0])
    state = queue_for(store).status(tenant, campaign)
    if digest(row[0]) != state["brief_sha256"]:
        raise ValueError("Campaign manifest and queue digest mismatch")
    if manifest["engine_version"] != ENGINE:
        raise ValueError("Campaign requires a different runtime version")
    return manifest, state


def pinned_data(store, brief):
    pin = brief["dataset"]
    if pin is None:
        return None, None
    return load_dataset(store, brief["tenant_id"], brief["campaign_id"], brief["asset_id"],
                        pin["id"], pin["version"])


def campaign_init(store, tenant, campaign, spec):
    spec = check_manifest(spec, tenant, campaign)
    data, _ = pinned_data(store, spec)
    if spec["capture"]:
        replay(store, spec)
    config = json.loads(plain_path(ROLES).read_text(encoding="utf-8"))
    roles = {r["station"]: r["id"] for r in config["roles"]}
    routers = [roles[f"Station-{i}"] for i in range(1, 7)]
    if len(set(routers)) != 6:
        raise ValueError("Six distinct station routers required")
    with registry(store, tenant, campaign, create=True, write=True) as db:
        old = db.execute("SELECT bytes FROM manifest WHERE id=1").fetchone()
        created = json.loads(old[0])["created_at"] if old else now()
        manifest = {**spec, "engine_version": ENGINE, "created_at": created, "routers": routers,
                    "budget_ref": "local-tools/no-external-spend", "input_versions": {
                        "dataset": data, "capture": spec["capture"], "queries": digest(canonical(spec["queries"])),
                        "editorial": digest(canonical(spec["editorial"])) if spec["editorial"] else None}}
        raw = canonical(manifest)
        if old and raw != old[0]:
            raise ValueError("Campaign ID already pinned to another manifest")
        if not old:
            db.execute("INSERT INTO manifest VALUES(1,?)", (raw,))
    # Commit the pinned timestamp first: a crash between files is recoverable with
    # the same inputs and digest on the next init.
    queue_for(store, create=True).init(tenant, campaign, manifest)
    return {"tenant_id": tenant, "campaign_id": campaign, "manifest_sha256": digest(raw),
            "input_versions": manifest["input_versions"], "created": not bool(old)}


def replay(store, brief):
    from .captures import replay_capture
    return replay_capture(campaign_dir(store, brief["tenant_id"], brief["campaign_id"]), brief["capture"],
                          tenant=brief["tenant_id"], asset=brief["asset_id"])


def station(store, brief, n, prior, worker_session, reviewed_at):
    dataset, metrics = pinned_data(store, brief)
    if dataset != brief["input_versions"]["dataset"]:
        raise ValueError("Dataset differs from the campaign pin")
    if n == 1:
        return {"goal": brief["goal"], "baseline": metrics["totals"] if metrics else None,
                "dataset": dataset, "baseline_status": "OBSERVED" if dataset else "UNKNOWN"}
    if n == 2:
        return {**map_queries(brief["queries"]),
                "research_status": "OBSERVATIONS_MAPPED" if brief["queries"] else "NO_QUERY_EXPORT"}
    if n == 3:
        return {"audit": replay(store, brief) if brief["capture"] else None,
                "status": "CAPTURE_REPLAYED" if brief["capture"] else "CAPTURE_UNAVAILABLE"}
    if n == 4:
        editorial = brief["editorial"]
        return {"draft": editorial["draft"] if editorial else None,
                "draft_status": "LOCAL_DRAFT" if editorial else "NO_DRAFT_SUPPLIED",
                "publish_allowed": False}
    if n == 5:
        return {"dataset": dataset, "totals": metrics["totals"] if metrics else None,
                "interpretation": "OBSERVATION_ONLY" if dataset else "UNKNOWN",
                "measurement_due_at": brief["measurement_due_at"]}
    if n == 6:
        editorial = brief["editorial"]
        review = None
        if editorial:
            from .reviews import review_final, verify_review
            draft = prior[3]["output"]["draft"]
            review = review_final(editorial["asset"], draft, editorial["source_registry"],
                                  reviewer_identity="local-editorial-validator", reviewer_run_id=worker_session,
                                  reviewed_at=reviewed_at, clinical_receipt=editorial["clinical_receipt"])
            verify_review(review, editorial["asset"], draft, editorial["source_registry"],
                          clinical_receipt=editorial["clinical_receipt"])
        return {"dataset": dataset, "reviewed_stations": [digest(canonical(p)) for p in prior],
                "editorial_review": review, "publish_allowed": False, "business_outcome": "UNKNOWN",
                "acceptance_status": review["decision"] if review else "TECHNICAL_REPLAY_ONLY"}
    raise ValueError("Invalid station")


def validate_receipt(receipt, n, brief, prior, expected_session):
    if (receipt.get("tenant_id"), receipt.get("campaign_id"), receipt.get("asset_id"), receipt.get("station"),
        receipt.get("router"), receipt.get("worker_session_id"), receipt.get("adapter")) != (
            brief["tenant_id"], brief["campaign_id"], brief["asset_id"], n, brief["routers"][n-1],
            expected_session, TOOLS[n-1]):
        raise ValueError("Execution receipt scope or session mismatch")
    if (receipt["input_refs"] != input_refs(brief, prior)
            or receipt["output_refs"] != [digest(canonical(receipt["output"]))]
            or utc_timestamp(receipt["finished_at"]) < utc_timestamp(receipt["started_at"])
            or receipt["exit_reason"] != "COMPLETED"
            or receipt["provider"] != "local-python" or receipt["requested_model"] != "NOT_REQUESTED"
            or receipt["actual_model"] != "UNKNOWN" or receipt["model_used"] is not False
            or receipt["usage"] != "UNKNOWN" or type(receipt["external_cost"]) is not int
            or receipt["external_cost"] != 0 or type(receipt["worker_pid"]) is not int
            or receipt["worker_pid"] < 1 or not expected_session.startswith("local-")):
        raise ValueError("Invalid execution provenance")


def input_refs(brief, prior):
    return {"manifest_sha256": digest(canonical(brief)), "inputs": brief["input_versions"],
            "previous_report": digest(canonical(prior[-1])) if prior else None}


def verified_reports(store, brief, state):
    tenant, campaign = brief["tenant_id"], brief["campaign_id"]
    prior = []
    with registry(store, tenant, campaign) as db:
        for job in state["jobs"]:
            if job["state"] != "SUCCEEDED":
                continue
            n = job["station"]
            row = db.execute("SELECT bytes FROM report WHERE hash=?", (job["artifact_sha256"],)).fetchone()
            if not row or n != len(prior)+1 or digest(row[0]) != job["artifact_sha256"]:
                raise ValueError("Missing or altered campaign report")
            receipt = json.loads(row[0])
            validate_receipt(receipt, n, brief, prior, job["session_id"])
            if receipt["attempt_id"] != job["attempt"]:
                raise ValueError("Execution receipt does not match queue attempt")
            expected = station(store, brief, n, prior, job["session_id"], receipt["started_at"])
            if canonical(receipt["output"]) != canonical(expected):
                raise ValueError("Output differs from pinned evidence replay")
            prior.append(receipt)
    return prior


def validated_station_output(store, tenant, campaign, station_number, attempt, session_id, checksum):
    """Replay a previously materialized attempt before an operator resolves it."""
    brief, state = read_manifest(store, tenant, campaign)
    prior = verified_reports(store, brief, state)
    if 1 <= station_number <= len(prior):
        saved = prior[station_number-1]
        if (saved["attempt_id"], saved["worker_session_id"], digest(canonical(saved))) != (attempt, session_id, checksum):
            raise ValueError("Receipt conflicts with completed station")
        return
    if station_number != len(prior)+1 or not is_hash(checksum):
        raise ValueError("Unresolved station mismatch")
    job = state["jobs"][station_number-1]
    if job["state"] != "RECONCILE" or attempt != job["attempt"]:
        raise ValueError("Resolution requires a matching attempt awaiting reconciliation")
    with registry(store, tenant, campaign) as db:
        row = db.execute("SELECT bytes FROM report WHERE hash=?", (checksum,)).fetchone()
    if not row or digest(row[0]) != checksum:
        raise ValueError("No validated output for this operation")
    receipt = json.loads(row[0])
    validate_receipt(receipt, station_number, brief, prior, session_id)
    expected = station(store, brief, station_number, prior, session_id, receipt["started_at"])
    if receipt["attempt_id"] != attempt or canonical(receipt["output"]) != canonical(expected):
        raise ValueError("Resolution receipt differs from pinned attempt replay")


def release_inputs(store, tenant, campaign):
    """Return operator-pinned editorial inputs only after replay of every station."""
    brief, state = read_manifest(store, tenant, campaign)
    reports = verified_reports(store, brief, state)
    if len(reports) != 6 or not brief["editorial"]:
        raise ValueError("Campaign editorial review unavailable")
    verify_schedule(brief, state)
    editorial = brief["editorial"]
    return (editorial["asset"], reports[3]["output"]["draft"], editorial["source_registry"],
            editorial["clinical_receipt"], reports[5]["output"]["editorial_review"])


def local_worker(request):
    # A fixed local adapter executes in this process. No model, shell command,
    # executable path or remote provider is accepted from a manifest.
    store, tenant, campaign = request["store"], request["tenant"], request["campaign"]
    brief, state = read_manifest(store, tenant, campaign)
    prior = verified_reports(store, brief, state)
    n = request["station"]
    if n != len(prior)+1 or TOOLS[n-1] not in brief["allowed_tools"] or "read_local" not in brief["scope"]:
        raise ValueError("Station outside approved local tool scope")
    if n == 4 and "draft_local" not in brief["scope"]:
        raise ValueError("Local draft capability required")
    session = "local-" + uuid4().hex
    start = now()
    result = station(store, brief, n, prior, session, start)
    return {"tenant_id": tenant, "campaign_id": campaign, "asset_id": brief["asset_id"],
            "job_id": f"S{n}", "station": n, "router": brief["routers"][n-1],
            "attempt_id": request["attempt"], "worker_session_id": session, "worker_pid": os.getpid(),
            "adapter": TOOLS[n-1], "provider": "local-python", "requested_model": "NOT_REQUESTED",
            "actual_model": "UNKNOWN", "model_used": False, "usage": "UNKNOWN", "external_cost": 0,
            "started_at": start, "finished_at": now(), "input_refs": input_refs(brief, prior),
            "output": result, "output_refs": [digest(canonical(result))], "exit_reason": "COMPLETED"}


def step(store, tenant, campaign):
    brief, _ = read_manifest(store, tenant, campaign)
    q = queue_for(store)
    job = q.claim(tenant, campaign, "supervised-dispatcher", lease_seconds=120)
    if not job:
        return {"worked": False, "queue_state": q.status(tenant, campaign)["state"]}
    n, token = job["station"], job["token"]
    if TOOLS[n-1] not in brief["allowed_tools"] or "read_local" not in brief["scope"] or (
            n == 4 and "draft_local" not in brief["scope"]):
        q.fail(tenant, campaign, token, "POLICY")
        raise ValueError("Required station capability was not granted")
    try:
        payload = {"store": str(store_location(store)), "tenant": tenant, "campaign": campaign,
                   "station": n, "attempt": job["attempt"]}
        run = subprocess.run([sys.executable, "-m", "src.seo.runtime", "--local-worker"],
                             cwd=ROOT, input=canonical(payload), capture_output=True, timeout=60)
        if run.returncode or len(run.stdout) > LIMIT * 4:
            raise ValueError("Local station failed to validate its scoped input")
        receipt = json.loads(run.stdout)
        state = q.status(tenant, campaign)
        prior = verified_reports(store, brief, state)
        validate_receipt(receipt, n, brief, prior, receipt["worker_session_id"])
        if receipt["attempt_id"] != job["attempt"] or len(prior) != n-1:
            raise ValueError("Stale execution attempt")
        if canonical(receipt["output"]) != canonical(station(store, brief, n, prior, receipt["worker_session_id"], receipt["started_at"])):
            raise ValueError("Local adapter failed output replay")
        data = canonical(receipt)
        checksum = digest(data)
        with registry(store, tenant, campaign, write=True) as db:
            db.execute("INSERT INTO report VALUES(?,?) ON CONFLICT DO NOTHING", (checksum, data))
        if n == 5:
            q.schedule_measurement(tenant, campaign, "followup", utc_timestamp(brief["measurement_due_at"]))
        q.complete(tenant, campaign, token, receipt["worker_session_id"], checksum)
        return {"worked": True, "station": n, "report_sha256": checksum, "receipt": receipt}
    except subprocess.TimeoutExpired:
        q.fail(tenant, campaign, token, "TRANSIENT")
        raise
    except (OSError, ValueError, TypeError, KeyError, csv.Error, sqlite3.Error):
        q.fail(tenant, campaign, token, "INVALID_OUTPUT")
        raise


def measurement_result(store, brief, version):
    tenant, campaign = brief["tenant_id"], brief["campaign_id"]
    baseline = brief["input_versions"]["dataset"]
    reason = ("Subsequent authorized dataset required" if baseline else
              "No baseline dataset was authorized for this campaign; pin the baseline in a new iteration")
    result = {"state": "WAITING_DATA", "reason": reason,
              "measurement": "followup", "business_outcome": "UNKNOWN"}
    if version is not None:
        if not baseline or version <= baseline["dataset_version"]:
            raise ValueError("A later version of the campaign baseline dataset is required")
        ref, parsed = load_dataset(store, tenant, campaign, brief["asset_id"], baseline["dataset_id"], version)
        if (ref["period_start"] <= baseline["period_end"] or
                any(ref.get(k) != baseline.get(k) for k in ("timezone", "definition", "source_kind", "filter", "service",
                                                            "currency", "locale", "followup_days"))):
            raise ValueError("Follow-up requires a later comparable period")
        # Completeness concerns observations. A rate with a measured zero
        # denominator is undefined even in a complete, final export.
        fields = OBSERVED_FIELDS[ref["definition"]]
        if ref["quality_flags"] or any(parsed["totals"][key] is None for key in fields):
            result.update(reason="Incomplete follow-up dataset", dataset=ref)
        else:
            result.update(state="MEASURED", reason="OBSERVATION_ONLY", dataset=ref, totals=parsed["totals"])
    return result


def verify_schedule(brief, state):
    if not any(m["measurement"] == "followup" and m["due_at"] == utc_timestamp(brief["measurement_due_at"])
               and m["state"] in ("SCHEDULED", "DUE") for m in state["measurements"]):
        raise ValueError("Pinned campaign follow-up missing")


def consume(store, brief, state, version):
    tenant, campaign = brief["tenant_id"], brief["campaign_id"]
    due = any(m["measurement"] == "followup" and m["state"] == "DUE" for m in state["measurements"])
    if not due:
        if version is not None:
            raise ValueError("Follow-up is not due yet")
        return None
    verify_schedule(brief, state)
    result = measurement_result(store, brief, version)
    with registry(store, tenant, campaign, write=True) as db:
        old = db.execute("SELECT state,result FROM reading WHERE measurement='followup'").fetchone()
        if old:
            previous = json.loads(old["result"])
            if old["state"] == "MEASURED":
                if version is not None and canonical(result) != old["result"]:
                    raise ValueError("Follow-up is already recorded with another version")
                return previous
            if version is None:
                return previous
        db.execute("INSERT INTO reading VALUES ('followup',?,?) ON CONFLICT(measurement) DO UPDATE SET state=excluded.state,result=excluded.result",
                   (result["state"], canonical(result)))
    return result


def register(commands):
    for name in sorted(ACTIONS):
        command = commands.add_parser(name, help="Supervised local campaign: " + name)
        command.add_argument("--store", type=Path, required=True)
        for key in ("tenant", "campaign"):
            command.add_argument("--"+key, required=True)
        if name == "campaign-init":
            command.add_argument("--manifest", type=Path, required=True)
        if name == "campaign-tick":
            command.add_argument("--measurement-version", type=int)
        if name == "dataset-register":
            command.add_argument("--file", type=Path, required=True)
            command.add_argument("--kind", choices=["metrics", "appointments"], required=True)
            command.add_argument("--source-kind", choices=["authorized-export", "fixture"], default="authorized-export")
            for key in ("dataset", "asset", "source", "start", "end", "service", "as-of"):
                command.add_argument("--"+key, required=key not in ("service", "as-of"))


def handle(args):
    store, tenant, campaign = args.store, args.tenant, args.campaign
    if args.action == "dataset-register":
        return register_dataset(store, tenant, campaign, args.asset, args.dataset, args.kind, args.file,
                                source=args.source, start=args.start, end=args.end, service=args.service,
                                as_of=args.as_of, source_kind=args.source_kind)
    if args.action == "campaign-init":
        with plain_path(args.manifest.absolute()).open("rb") as f:
            raw = f.read(LIMIT+1)
        if len(raw) > LIMIT:
            raise ValueError("Manifest exceeds local evidence size limit")
        return campaign_init(store, tenant, campaign, json.loads(raw.decode("utf-8-sig")))
    if args.action == "campaign-step":
        return step(store, tenant, campaign)
    if args.action == "campaign-run":
        for _ in range(6):
            if not step(store, tenant, campaign)["worked"]:
                break
    brief, state = read_manifest(store, tenant, campaign)
    if args.action == "campaign-tick":
        q = queue_for(store)
        q.tick(tenant, campaign)
        state = q.status(tenant, campaign)
        consume(store, brief, state, args.measurement_version)
    with registry(store, tenant, campaign) as db:
        reading = db.execute("SELECT result,state FROM reading WHERE measurement='followup'").fetchone()
    summary = {"tenant_id": tenant, "campaign_id": campaign, "asset_id": brief["asset_id"],
               "queue_state": state["state"],
               "execution_status": "SUCCEEDED" if state["state"] == "REPORTS_VERIFIED" else state["state"],
               "business_outcome": "UNKNOWN", "acceptance_status": "NOT_VERIFIED",
               "measurements": state["measurements"], "reading": json.loads(reading[0]) if reading else None,
               "jobs": state["jobs"]}
    if args.action in ("campaign-run", "campaign-verify"):
        reports = verified_reports(store, brief, state)
        if len(reports) != 6:
            raise ValueError("Campaign has incomplete station evidence: " + state["state"])
        verify_schedule(brief, state)
        if reading:
            saved = json.loads(reading[0])
            if not isinstance(saved, dict):
                raise ValueError("Invalid stored measurement object")
            dataset = saved.get("dataset")
            if not any(m["measurement"] == "followup" and m["state"] == "DUE" for m in state["measurements"]):
                raise ValueError("Reading has no due measurement")
            if dataset is not None and not isinstance(dataset, dict):
                raise ValueError("Invalid follow-up dataset reference")
            expected = measurement_result(store, brief, dataset["dataset_version"] if dataset else None)
            if canonical(expected) != reading[0] or expected["state"] != reading["state"]:
                raise ValueError("Follow-up result differs from dataset replay")
        summary.update(acceptance_status=reports[-1]["output"]["acceptance_status"],
                       evidence_status="LOCAL_TOOL_EXECUTIONS_VERIFIED", reports=reports)
    return summary


if __name__ == "__main__" and sys.argv[1:] == ["--local-worker"]:
    result = local_worker(json.loads(sys.stdin.buffer.read()))
    sys.stdout.buffer.write(canonical(result))
