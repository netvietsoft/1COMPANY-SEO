"""Version pin and input inventory for a sealed, local fixture snapshot."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path("tests/fixtures/seo-v2")
RESOURCES = ("infra/studio-daemon/studio-roles.config.json", "Docs/Knowledge/SEO_ERROR_REGISTER.md",
             "Task Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt")
MODULES = ("fixture", "snapshots", "content", "crawl", "metrics", "queue", "policy")
DBS = ("queue.sqlite3", "fixture-policy.sqlite3")


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def engine_version():
    version = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
    files = [f"src/seo/{m}.py" for m in MODULES]
    revision = None
    state = "UNVERSIONED"
    if version.returncode == 0:
        revision = version.stdout.strip()
        changed = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", *files],
                                 capture_output=True, check=True, timeout=10)
        state = "WORKTREE" if changed.stdout.strip() else "COMMITTED"
    code = hashlib.sha256()
    for module in MODULES:
        source = (ROOT / "src" / "seo" / f"{module}.py").read_text(encoding="utf-8")
        code.update(module.encode() + b"\x00" + source.encode() + b"\x00")
    return {"commit": revision, "state": state, "source_sha256": code.hexdigest()}


def inventory(root):
    paths = sorted([path.relative_to(root) for path in (root / FIXTURES).rglob("*") if path.is_file()]
                   + [Path(name) for name in RESOURCES])
    if len(paths) > 260:
        raise ValueError("Too many snapshot inputs")
    result = {}
    for rel in paths:
        file = root / rel
        if (not file.resolve(strict=True).is_relative_to(root.resolve())
                or any(p.is_symlink() or p.is_junction() for p in (file, *file.parents))
                or file.stat().st_size > 4 * 1024 * 1024):
            raise ValueError("Invalid snapshot input")
        result[rel.as_posix()] = _digest(file.read_bytes())
    return result


def database_state(path):
    digest = hashlib.sha256()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        for line in db.iterdump():
            if line.startswith(('CREATE TABLE seo_snapshot_identity ', 'INSERT INTO "seo_snapshot_identity"')):
                continue
            digest.update(line.encode() + b"\n")
    return digest.hexdigest()


def seal(store, root, reports, version):
    hashes = inventory(root)
    for name in hashes:
        copied = store / "inputs" / name
        copied.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, copied)
    manifest = {"format": 1, "report_schema": version, "engine": engine_version(),
                "inputs": hashes, "station_hashes": reports,
                "databases": {name: database_state(store / name) for name in DBS}}
    data = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    (store / "manifest.json").write_bytes(data)
    with closing(sqlite3.connect(store / DBS[0])) as db:
        db.execute("CREATE TABLE IF NOT EXISTS seo_snapshot_identity (sha256 TEXT PRIMARY KEY)")
        db.execute("DELETE FROM seo_snapshot_identity")
        db.execute("INSERT INTO seo_snapshot_identity VALUES (?)", (_digest(data),))
        db.commit()


def open_snapshot(store, version):
    """Detect the archive from the DB too, so deleting a manifest cannot fall back."""
    db_path = store / DBS[0]
    manifest_path = store / "manifest.json"
    if not db_path.is_file():
        if manifest_path.exists() or (store / "inputs").exists():
            raise ValueError("Snapshot queue is missing")
        return None
    with closing(sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)) as db:
        sealed = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='seo_snapshot_identity'").fetchone()
        if not sealed and not manifest_path.exists() and not (store / "inputs").exists():
            return None
        if not sealed or not manifest_path.is_file() or manifest_path.is_symlink():
            raise ValueError("Missing or invalid snapshot manifest")
        data = manifest_path.read_bytes()
        if db.execute("SELECT sha256 FROM seo_snapshot_identity").fetchall() != [(_digest(data),)]:
            raise ValueError("Snapshot manifest digest differs")
    manifest = json.loads(data)
    if manifest["format"] != 1 or manifest["report_schema"] != version or manifest["engine"] != engine_version():
        raise ValueError(f"Incompatible snapshot engine. Restore checkout {manifest['engine']['commit']} with the recorded source digest")
    if manifest["inputs"] != inventory(store / "inputs"):
        raise ValueError("Snapshot inputs differ from recorded version")
    return manifest
