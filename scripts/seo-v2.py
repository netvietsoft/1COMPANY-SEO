"""Run supervised SEO campaigns, import aggregate data and replay offline fixtures."""
import argparse
import csv
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.seo.fixture import ROOT, execute, snapshot
from src.seo.appointments import import_appointments
from src.seo.metrics import import_metrics
from src.seo.queue import QueueError
from src.seo import runtime, captures, releases, resolve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    runtime.register(commands)
    captures.register(commands)
    resolve.register(commands)
    releases.register(commands)
    help_text = {"fixture": "Run or resume all six synthetic stations",
                 "step": "Run the next ready synthetic station",
                 "status": "Show queued jobs without re-verifying evidence",
                 "verify": "Reopen every artifact and replay the inputs",
                 "tick": "Recover expired leases and mark due measurements"}
    for name, help_message in help_text.items():
        command = commands.add_parser(name, help=help_message)
        command.add_argument("--store", type=Path, default=ROOT / ".tmp" / "seo-v2",
                             help="Dedicated local directory for the fixture DB and reports")
    backup = commands.add_parser("snapshot", help="Copy and verify one completed fixture")
    backup.add_argument("--store", type=Path, default=ROOT / ".tmp" / "seo-v2")
    backup.add_argument("--to", type=Path, required=True, help="New backup directory")
    importer = commands.add_parser("import-csv", help="Validate an explicitly scoped aggregate export")
    importer.add_argument("file", type=Path)
    for field in ("tenant", "campaign", "asset", "source", "start", "end"):
        importer.add_argument("--" + field, required=True)
    appointments = commands.add_parser("import-appointments", help="Validate weekly aggregate organic appointments")
    appointments.add_argument("file", type=Path)
    for field in ("tenant", "campaign", "asset", "source", "service", "start", "end", "as-of"):
        appointments.add_argument("--" + field, required=True)
    args = parser.parse_args()
    try:
        if args.action in runtime.ACTIONS:
            result = runtime.handle(args)
        elif args.action in {"capture-pilot", "capture-replay"}:
            result = captures.handle(args)
        elif args.action == "resolve-job":
            result = resolve.run(args)
        elif args.action in {"release-plan", "release-simulate"}:
            result = releases.handle(args)
        elif args.action == "snapshot":
            result = snapshot(args.store, args.to)
        elif args.action == "import-csv":
            result = import_metrics(args.file, args.tenant, args.campaign, args.start, args.end,
                                    asset_id=args.asset, expected_source=args.source,
                                    source_kind="authorized-export")
        elif args.action == "import-appointments":
            result = import_appointments(args.file, tenant=args.tenant, campaign=args.campaign,
                                         asset=args.asset, source=args.source, service=args.service,
                                         start=args.start, end=args.end, as_of=args.as_of)
        else:
            result = execute(args.action, args.store)
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (OSError, ValueError, TypeError, KeyError, csv.Error, sqlite3.Error, QueueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=True), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
