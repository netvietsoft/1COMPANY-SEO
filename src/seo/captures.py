"""Content-addressed snapshots of a small set of authorized public SEO pages."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from .fixture import plain_path, store_location


PARSER = "server-head-html-v1"
MAX_BYTES = 2 * 1024 * 1024
MAX_PAGES = 16
AGENT = "1CompanySEO/2.0"
PILOT_ASSET = "matanhsang.com"


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


class _Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head = False
        self.descriptions = 0
        self.canonicals = []

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        if tag == "body":
            self.in_head = False
        if self.in_head:
            fields = {k: v or "" for k, v in attrs}
            if tag == "meta" and fields.get("name", "").lower() == "description" and fields.get("content", "").strip():
                self.descriptions += 1
            if tag == "link" and "canonical" in fields.get("rel", "").lower().split():
                self.canonicals.append(fields.get("href", ""))

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


def _observation(page, raw, asset):
    url = urlsplit(page["url"])
    if (url.scheme != "https" or url.netloc != asset or url.query or url.fragment
            or url.username or url.password or not url.path.startswith("/")):
        raise ValueError("Capture outside authorized HTTPS asset")
    instant = datetime.fromisoformat(page["fetched_at"])
    if instant.tzinfo is None or page["http_status"] != 200:
        raise ValueError("Expected a timestamped HTTP 200 observation")
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("Empty or oversized capture")
    kind = page["content_type"].split(";")[0].strip().lower()
    observation = {key: page[key] for key in ("url", "fetched_at", "http_status", "content_type")}
    observation.update(bytes=len(raw), sha256=_sha(raw))
    if kind == "text/plain" and url.path == "/robots.txt":
        return observation
    if kind != "text/html":
        raise ValueError("Only captured HTML or robots.txt is supported")
    parser = _Head()
    parser.feed(raw.decode("utf-8-sig"))
    parser.close()
    observation.update(descriptions_with_text=parser.descriptions, canonical_count=len(parser.canonicals),
                       self_canonical=len(parser.canonicals) == 1 and bool(parser.canonicals[0].strip())
                       and urljoin(page["url"], parser.canonicals[0]) == page["url"])
    return observation


def _scope_dir(campaign_dir):
    return plain_path(store_location(campaign_dir) / "captures")


def _path(folder, digest, suffix):
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid capture digest")
    return plain_path(folder / (digest + suffix))


def _read(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Oversized capture artifact")
    return data


def _save(folder, data, suffix):
    digest = _sha(data)
    dest = _path(folder, digest, suffix)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        name = tmp.name
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        except BaseException:
            tmp.close()
            Path(name).unlink(missing_ok=True)
            raise
    try:
        try:
            os.link(name, dest)
        except FileExistsError:
            if _read(dest, len(data)) != data:
                raise ValueError("Changed immutable capture artifact")
    finally:
        Path(name).unlink(missing_ok=True)
    return digest


def save_capture(campaign_dir, pages, *, tenant, asset):
    """Store (metadata, raw bytes) pairs under a private per-campaign directory."""
    folder = _scope_dir(campaign_dir)
    if not 0 < len(pages) <= MAX_PAGES:
        raise ValueError("Capture page limit")
    observations = []
    seen = set()
    for meta, raw in pages:
        page = _observation(meta, raw, asset)
        if page["url"] in seen:
            raise ValueError("Duplicate capture URL")
        seen.add(page["url"])
        _save(folder, raw, ".bin")
        observations.append(page)
    manifest = {"tenant_id": tenant, "asset_id": asset, "parser_version": PARSER,
                "access_class": "public_web_private_snapshot", "pages": observations}
    return _save(folder, _encoded(manifest), ".json")


def replay_capture(campaign_dir, capture_id, *, tenant, asset):
    folder = _scope_dir(campaign_dir)
    raw = _read(_path(folder, capture_id, ".json"), 256 * 1024)
    if _sha(raw) != capture_id:
        raise ValueError("Capture manifest digest mismatch")
    record = json.loads(raw)
    if (record["tenant_id"], record["asset_id"], record["parser_version"], record["access_class"]) != (
            tenant, asset, PARSER, "public_web_private_snapshot"):
        raise ValueError("Capture scope or parser version mismatch")
    if not 0 < len(record["pages"]) <= MAX_PAGES:
        raise ValueError("Capture page limit")
    for page in record["pages"]:
        data = _read(_path(folder, page["sha256"], ".bin"), MAX_BYTES)
        if _encoded(_observation(page, data, asset)) != _encoded(page):
            raise ValueError("Recorded HTML observation differs from capture bytes")
    return {"capture_id": capture_id, **record}


def collect_pilot(campaign_dir, *, tenant, asset):
    """Fixed, opt-in read-only sample for the assigned hospital."""
    if (tenant, asset) != ("matanhsang", PILOT_ASSET):
        raise ValueError("Pilot collector restricted to the assigned hospital")
    origin = "https://" + asset
    pages = []
    rules = RobotFileParser()
    delay = 1
    for path in ("/robots.txt", "/", "/lien-he/", "/category/lasik/"):
        url = origin + path
        if pages:
            if not rules.can_fetch(AGENT, url):
                raise ValueError("Sample blocked by robots policy")
            time.sleep(delay)
        proc = subprocess.run(["curl.exe" if os.name == "nt" else "curl", "--disable", "--silent",
                               "--show-error", "--max-time", "15", "--proto", "=https",
                               "--max-filesize", str(MAX_BYTES), "--user-agent", AGENT,
                               "--write-out", "\n%{http_code}|%{content_type}", url],
                              capture_output=True, timeout=20)
        if proc.returncode:
            raise ValueError(f"Public sample failed at {path} (curl {proc.returncode})")
        body, summary = proc.stdout.rsplit(b"\n", 1)
        status, ctype = summary.decode("ascii").split("|", 1)
        meta = {"url": url, "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "http_status": int(status), "content_type": ctype}
        _observation(meta, body, asset)
        if path == "/robots.txt":
            if not ctype.lower().startswith("text/plain"):
                raise ValueError("Expected plain text robots.txt")
            rules.parse(body.decode("utf-8-sig").splitlines())
            rate = rules.request_rate(AGENT)
            delay = max(1, rules.crawl_delay(AGENT) or 0, rate.seconds / max(1, rate.requests) if rate else 0)
            if delay > 30:
                raise ValueError("Robots delay exceeds bounded pilot time")
        pages.append((meta, body))
    return save_capture(campaign_dir, pages, tenant=tenant, asset=asset)


def register(commands):
    for name in ("capture-pilot", "capture-replay"):
        cmd = commands.add_parser(name, help="Record or replay an authorized fixed public HTML sample")
        cmd.add_argument("--store", required=True, type=Path)
        for key in ("tenant", "campaign", "asset"):
            cmd.add_argument("--" + key, required=True)
        if name == "capture-replay":
            cmd.add_argument("--capture", required=True)


def handle(args):
    from .datasets import campaign_dir
    path = campaign_dir(args.store, args.tenant, args.campaign)
    capture = (collect_pilot(path, tenant=args.tenant, asset=args.asset)
               if args.action == "capture-pilot" else args.capture)
    return replay_capture(path, capture, tenant=args.tenant, asset=args.asset)
