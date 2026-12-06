"""Apply scoped, private operator decisions to blocked or uncertain queue jobs."""
import hashlib
import json
import os
import re
from pathlib import Path
from .datasets import canonical

from .fixture import (CAMPAIGN, TENANT, build_report, encode, fixture_inputs,
                      measurement_due, plain_path, policy_path, store_location, verified_prefix)
from .policy import verify_fixture_policy
from .queue import CampaignQueue, QueueError


def operator_identity():
    """Resolve the OS principal, independent of CLI arguments and username env vars."""
    if os.name != "nt":
        return f"uid:{os.geteuid()}"
    import ctypes
    size = ctypes.c_ulong(0)
    api = ctypes.windll.secur32.GetUserNameExW
    api(2, None, ctypes.byref(size))  # NameSamCompatible: domain plus Windows user
    name = ctypes.create_unicode_buffer(size.value)
    if not api(2, name, ctypes.byref(size)):
        raise QueueError("Unable to establish local operator identity")
    return name.value.casefold()


def _document(path, *, digest=None, limit=131072):
    with plain_path(path).open("rb") as f:
        raw = f.read(limit + 1)
    if len(raw) > limit or (digest and hashlib.sha256(raw).hexdigest() != digest):
        raise QueueError("operator document size or digest mismatch")
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise QueueError("expected an operator JSON document")
    return parsed


def _digest(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise QueueError("expected a lowercase SHA-256 identifier")
    return value


def _verify_completed(base, queue, record):
    digest = _digest(record["artifact_sha256"])
    station = record["station"]
    tenant, campaign = record["tenant"], record["campaign"]
    inputs = None
    if (tenant, campaign) == (TENANT, CAMPAIGN):
        candidate = fixture_inputs()
        pin = hashlib.sha256(canonical({**candidate[0], "inputs_sha256": candidate[2]})).hexdigest()
        if pin == queue.status(tenant, campaign)["brief_sha256"]:
            inputs = candidate
    if inputs is None:
        from .runtime import validated_station_output
        validated_station_output(base, tenant, campaign, station, record["attempt"],
                                 record["session_id"], digest)
        return
    folder = base / "artifacts" / tenant / campaign
    source = _document(folder / f"{digest}.json", digest=digest, limit=4 * 1024 * 1024)
    brief, routers, inputs_hash = inputs
    previous = verified_prefix(queue, folder, inputs)[:station - 1]
    if len(previous) != station - 1:
        raise QueueError("missing station dependencies")
    expected = build_report(station, record["session_id"], routers, inputs_hash, previous, brief)
    if encode(source) != encode(expected) or hashlib.sha256(encode(expected)).hexdigest() != digest:
        raise QueueError("fixture output differs from actual inputs")
    if station == 4 and verify_fixture_policy(policy_path(base)) != source["output"]["release_gate"]:
        raise QueueError("fixture policy evidence mismatch")
    if station == 5 and not any(m["measurement"] == "fixture-followup" and
                                m["due_at"] == measurement_due(brief) and m["state"] in {"SCHEDULED", "DUE"}
                                for m in queue.status(tenant, campaign)["measurements"]):
        raise QueueError("fixture measurement evidence mismatch")


def register(commands):
    cmd = commands.add_parser("resolve-job", help="Apply an authorized local operator resolution")
    cmd.add_argument("--store", required=True, type=Path)
    for field in ("tenant", "campaign", "record"):
        cmd.add_argument("--" + field, required=True)


def run(args):
    base = store_location(args.store)
    db = plain_path(base / "queue.sqlite3")
    if not db.is_file():
        raise QueueError("campaign database unavailable")
    for suffix in ("-wal", "-shm", "-journal"):
        plain_path(base / ("queue.sqlite3" + suffix))
    private = base / "operator-resolutions"
    actor = operator_identity()
    grants = _document(private / "operators.json").get("grants")
    expected_grant = {"actor": actor, "tenant": args.tenant, "campaign": args.campaign}
    if not isinstance(grants, list) or expected_grant not in grants:
        raise QueueError("operator has no resolution grant for this campaign")
    resolution_id = _digest(args.record)
    record = _document(private / f"{resolution_id}.json", digest=resolution_id)
    scope = dict(tenant=args.tenant, campaign=args.campaign)
    if record.get("actor") != actor or any(record.get(k) != v for k, v in scope.items()):
        raise QueueError("operator record scope or actor mismatch")
    if (record.get("retry_policy") != "remaining_attempts" or
            type(record.get("additional_external_budget")) is not int or record["additional_external_budget"] != 0):
        raise QueueError("operator resolution cannot extend retry or external spending authority")
    station, attempt = record["station"], record["attempt"]
    if type(station) is not int or not 1 <= station <= 6 or type(attempt) is not int or attempt < 1:
        raise QueueError("invalid station or attempt")
    proof_sha = _digest(record["evidence_sha256"])
    proof = _document(private / "evidence" / f"{proof_sha}.json", digest=proof_sha)
    bound = ("tenant", "campaign", "station", "attempt", "input_version", "outcome")
    if (encode({k: proof.get(k) for k in bound}) != encode({k: record[k] for k in bound})
            or not isinstance(proof.get("reference"), str) or not proof["reference"].strip()):
        raise QueueError("evidence does not attest this exact attempt, outcome and input")
    queue = CampaignQueue(db)
    if record["outcome"] == "EXECUTED":
        if any(proof.get(k) != record[k] for k in ("session_id", "artifact_sha256")):
            raise QueueError("receipt does not match the observed session and output")
        _verify_completed(base, queue, record)
    return queue.resolve(**scope, resolution_id=resolution_id, station=station, attempt=attempt,
                         actor=actor, reason=record["reason"], input_version=record["input_version"],
                         outcome=record["outcome"], evidence_sha256=proof_sha,
                         session_id=record.get("session_id"), artifact_sha256=record.get("artifact_sha256"))
