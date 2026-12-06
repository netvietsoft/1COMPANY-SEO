"""Prepare and simulate one release of an independently reviewed, pinned local draft."""
from dataclasses import asdict
import json
from pathlib import Path

from .datasets import campaign_dir, canonical, digest
from .fixture import plain_path
from .policy import Change, PolicyError, PolicyLedger
from .reviews import verify_review
from .runtime import release_inputs


def proposed_change(store, tenant, campaign):
    asset, draft, registry, clinical, receipt = release_inputs(store, tenant, campaign)
    checked = verify_review(receipt, asset, draft, registry, clinical_receipt=clinical)
    if checked["decision"] != "READY_FOR_EDITORIAL_REVIEW":
        raise PolicyError("Release refused: editorial or clinical review incomplete")
    return Change(tenant, campaign, checked["asset_id"], "publish", "web.article",
                  checked["payload_hash"], checked["asset_version"]), canonical(draft)


def simulate(store, tenant, campaign, *, payload, approval, request, estimate, actual):
    change, reviewed = proposed_change(store, tenant, campaign)
    with plain_path(Path(payload).absolute()).open("rb") as stream:
        if stream.read(len(reviewed) + 1) != reviewed:
            raise PolicyError("Outbound bytes differ from approved final draft")
    # The mock target's observed version is provisioned separately by the operator.
    folder = campaign_dir(store, tenant, campaign)
    target = json.loads(plain_path(folder / "release-target.json").read_text(encoding="utf-8"))
    if target != {"tenant_id": tenant, "campaign_id": campaign, "asset_id": change.asset,
                  "asset_version": change.asset_version}:
        raise PolicyError("Simulated target version or scope changed")
    for suffix in ("", "-wal", "-shm", "-journal"):
        plain_path(folder / ("release-policy.sqlite3" + suffix))
    db = folder / "release-policy.sqlite3"
    if not db.is_file():
        raise PolicyError("Operator-provisioned simulation budget and approval required")
    ledger = PolicyLedger(db)
    decision = ledger.run_simulation(change, approval, request, estimate=estimate, actual=actual)
    return {"mode": "simulation", "provider_called": False, "payload_hash": digest(reviewed), **decision}


def register(commands):
    for name in ("release-plan", "release-simulate"):
        cli = commands.add_parser(name, help="Validate a pinned draft for local release simulation")
        cli.add_argument("--store", required=True, type=Path)
        for key in ("tenant", "campaign"):
            cli.add_argument("--" + key, required=True)
        if name == "release-simulate":
            cli.add_argument("--payload", type=Path, required=True)
            for key in ("approval", "request"):
                cli.add_argument("--" + key, required=True)
            cli.add_argument("--estimate", required=True, type=int)
            cli.add_argument("--actual", type=int, help="Omit to simulate an uncertain provider response")


def handle(args):
    if args.action == "release-plan":
        change, _ = proposed_change(args.store, args.tenant, args.campaign)
        return {"mode": "simulation", "change": asdict(change), "approval_required": True}
    return simulate(args.store, args.tenant, args.campaign, payload=args.payload, approval=args.approval,
                    request=args.request, estimate=args.estimate, actual=args.actual)
