"""Offline technical SEO audit of a versioned, synthetic HTTP capture."""

from collections import deque
from fnmatch import fnmatchcase
from hashlib import sha256
from html.parser import HTMLParser
import json
import ntpath
from pathlib import Path, PureWindowsPath
import re
from urllib.parse import urldefrag, urljoin, urlsplit
from xml.etree import ElementTree


ORIGIN = "https://fixture.invalid"
AGENT = "1CompanySEO"
MAX_MANIFEST_BYTES = 262144
is_reserved = getattr(ntpath, "isreserved", lambda name: PureWindowsPath(name).is_reserved())


class CaptureError(ValueError):
    """Missing, malformed or unsafe capture."""


def read_capture(root, name, limit):
    if not isinstance(name, str) or not re.fullmatch(r"[\w.\-/]+", name):
        raise CaptureError("Invalid capture filename")
    parts = name.split("/")
    if any(part in {"", ".", ".."} or part.endswith(".") or
           is_reserved(part) for part in parts):
        raise CaptureError("Invalid capture path component")
    file = root.joinpath(*parts).resolve()
    if not file.is_relative_to(root) or not file.is_file():
        raise CaptureError("Capture file missing or outside site directory")
    with file.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise OverflowError("Capture exceeds byte limit")
    return data


def in_scope(base, ref):
    if not isinstance(ref, str) or not ref.strip() or re.search(r"[\\\x00-\x1f\x7f]", ref):
        return None
    try:
        url = urldefrag(urljoin(base, ref.strip()))[0]
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme != "https" or parts.netloc.lower() != "fixture.invalid":
        return None
    return ORIGIN + (parts.path or "/") + ("?" + parts.query if parts.query else "")


class PageTags(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchors = []
        self.canonicals = []
        self.directives = set()
        self.base = None
        self.title = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        values = {key: value or "" for key, value in attrs}
        if tag == "title":
            self.in_title = True
        if tag == "base" and self.base is None and "href" in values:
            self.base = values["href"]
        if tag == "a" and values.get("href"):
            self.anchors.append(values["href"])
        if tag == "link" and "canonical" in values.get("rel", "").lower().split():
            self.canonicals.append(values.get("href", ""))
        if tag == "meta" and values.get("name", "").lower() == "robots":
            self.directives.update(re.findall(r"[\w-]+", values.get("content", "").lower()))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)

    @classmethod
    def parse(cls, data):
        tags = cls()
        tags.feed(data.decode("utf-8-sig"))
        tags.close()
        return tags


def robots_groups(body):
    """Read the fixture's Allow/Disallow subset, merging equally specific groups."""
    groups, agents, rules, sitemaps = [], [], [], []
    for line in body.decode("utf-8-sig").splitlines():
        key, sep, value = line.split("#", 1)[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if not sep:
            continue
        if key == "sitemap" and value:
            sitemaps.append(value)
        elif key == "user-agent":
            if rules:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
        elif key in {"allow", "disallow"} and agents:
            rules.append((value, key == "allow"))
    groups.append((agents, rules))
    specific = [items for names, items in groups if AGENT.lower() in names]
    selected = specific or [items for names, items in groups if "*" in names]
    return [rule for group in selected for rule in group], sitemaps


def allowed(path, rules):
    matches = []
    for pattern, permit in rules:
        if not pattern:
            continue
        exact = pattern.endswith("$")
        pattern = pattern[:-1] if exact else pattern
        # fnmatch treats '?' and '[' specially; robots only gives '*' that role.
        glob = pattern.replace("[", "[[]").replace("?", "[?]") + ("" if exact else "*")
        if fnmatchcase(path, glob):
            matches.append((len(pattern.replace("*", "").encode("utf-8")), permit))
    return max(matches, default=(0, True))[1]


def audit_site(site_dir, *, max_pages=100, max_depth=5, max_bytes=262144):
    """Audit the explicit fixture origin without opening sockets or changing files.

    site.json maps URL paths to synthetic status, body/redirect, optional rendered
    HTML, intent and media type. Missing routes describe capture gaps. The page
    limit counts admitted URLs including blocked entries and auxiliary sitemaps.
    """
    limits = {"max_pages": max_pages, "max_depth": max_depth, "max_bytes": max_bytes}
    for key, value in limits.items():
        upper = {"max_pages": 1000, "max_depth": 30, "max_bytes": 1048576}[key]
        if type(value) is not int or not (int(key != "max_depth") <= value <= upper):
            raise ValueError(f"Invalid {key}")
    root = Path(site_dir).resolve(strict=True)
    if not root.is_dir():
        raise CaptureError("Site directory required")
    manifest = read_capture(root, "site.json", MAX_MANIFEST_BYTES)
    spec = json.loads(manifest)
    if not isinstance(spec, dict) or spec.get("fixture") is not True or not isinstance(spec.get("routes"), dict):
        raise CaptureError("Expected a labelled fixture and route map")
    routes = spec["routes"]
    for path, route in routes.items():
        if not path.startswith("/") or in_scope(ORIGIN, path) != ORIGIN + path or not isinstance(route, dict):
            raise CaptureError("Invalid fixture route")
        if type(route.get("status")) is not int or not 100 <= route["status"] <= 599:
            raise CaptureError("Invalid fixture status")

    report = {"version": 1, "mode": "fixture", "origin": ORIGIN, "actual_index": "UNKNOWN",
              "manifest_sha256": sha256(manifest).hexdigest(), "limits": limits,
              "pages": [], "findings": [], "edges": [], "stops": {}}
    pending, admitted, sitemaps, redirects = deque(), set(), set(), {}
    edges = set()

    def finding(code, url, evidence):
        report["findings"].append({"code": code, "url": url, "evidence": evidence})

    def stopped(reason):
        report["stops"][reason] = report["stops"].get(reason, 0) + 1

    def enqueue(url, depth):
        if url in admitted:
            return
        if depth > max_depth:
            stopped("MAX_DEPTH")
        elif len(admitted) >= max_pages:
            stopped("MAX_PAGES")
        else:
            admitted.add(url)
            pending.append((url, depth))

    robots_url = ORIGIN + "/robots.txt"
    robots_route = routes.get("/robots.txt")
    if not robots_route:
        raise CaptureError("Explicit robots.txt capture required")
    status = robots_route["status"]
    report["robots"] = {"url": robots_url, "status": status}
    rules, maps = [], []
    if status == 200:
        try:
            body = read_capture(root, robots_route.get("body"), max_bytes)
        except OverflowError as exc:
            raise CaptureError("Cannot read robots within byte limit") from exc
        report["robots"]["sha256"] = sha256(body).hexdigest()
        rules, maps = robots_groups(body)
    elif status not in (404, 410):
        raise CaptureError("Unavailable robots policy")
    enqueue(ORIGIN + "/", 0)
    for location in maps:
        sitemap = in_scope(robots_url, location)
        if sitemap:
            sitemaps.add(sitemap)
            enqueue(sitemap, 0)
        else:
            finding("SITEMAP_OUT_OF_SCOPE", robots_url, location)

    while pending:
        url, depth = pending.popleft()
        path = url[len(ORIGIN):]
        route = routes.get(path)
        page = {"url": url, "depth": depth, "actual_index": "UNKNOWN"}
        report["pages"].append(page)
        if not allowed(path, rules):
            page["state"] = "ROBOTS_DISALLOWED"
            if route and route.get("intent") == "noindex":
                finding("ROBOTS_BLOCKS_NOINDEX_VERIFICATION", url, "robots disallow; declared intent=noindex")
            continue
        if route is None:
            page["state"] = "NOT_CAPTURED"
            finding("URL_NOT_IN_CAPTURE", url, "no matching manifest route")
            continue
        status = route["status"]
        page.update(state="CAPTURED", status=status)
        if status in (301, 302, 303, 307, 308):
            target = in_scope(url, route.get("location"))
            if not target:
                finding("REDIRECT_TARGET_BLOCKED", url, "missing or outside fixture origin")
                continue
            redirects[url] = target
            edges.add((url, "redirect", target))
            enqueue(target, depth + 1)
            continue
        if status != 200:
            finding("HTTP_STATUS", url, str(status))
            continue
        try:
            data = read_capture(root, route.get("body"), max_bytes)
        except OverflowError:
            page["state"] = "BYTE_LIMIT"
            stopped("MAX_BYTES")
            continue
        page["sha256"] = sha256(data).hexdigest()
        if url in sitemaps:
            try:
                if b"<!DOCTYPE" in data or b"<!ENTITY" in data or b"\x00" in data:
                    raise ValueError
                tree = ElementTree.fromstring(data.decode("utf-8-sig"))
                if tree.tag.split("}")[-1] != "urlset":
                    raise ValueError
                locations = [entry.findtext("{*}loc") for entry in tree.findall("{*}url")]
            except (ValueError, ElementTree.ParseError):
                finding("SITEMAP_INVALID_OR_UNSUPPORTED", url, page["sha256"])
                continue
            for location in locations:
                target = in_scope(url, location)
                if not target or not location.lower().startswith("https://"):
                    finding("SITEMAP_LOCATION_INVALID", url, location or "missing loc")
                    continue
                edges.add((url, "sitemap", target))
                enqueue(target, depth + 1)
            continue
        if route.get("media_type", "text/html") != "text/html":
            continue
        html = PageTags.parse(data)
        base = urljoin(url, html.base) if html.base else url
        page["title"] = "".join(html.title).strip()
        if not page["title"]:
            finding("TITLE_MISSING", url, page["sha256"])
        page["noindex"] = bool({"noindex", "none"} & html.directives)
        if page["noindex"] and route.get("intent") == "indexable":
            finding("NOINDEX_ON_INTENDED_INDEXABLE", url, page["sha256"])
        for ref in html.canonicals:
            canonical = in_scope(base, ref)
            if canonical != url:
                finding("CANONICAL_TARGET_DIFFERS", url, ref or "empty")
        if route.get("rendered"):
            try:
                rendered = read_capture(root, route["rendered"], max_bytes)
                comparison = PageTags.parse(rendered)
                page["rendered_sha256"] = sha256(rendered).hexdigest()
                if (html.anchors, html.title, html.canonicals, html.directives) != (
                        comparison.anchors, comparison.title, comparison.canonicals, comparison.directives):
                    finding("RENDERED_SNAPSHOT_DIFFERS", url, page["rendered_sha256"])
            except OverflowError:
                stopped("MAX_BYTES")
        for ref in html.anchors:
            target = in_scope(base, ref)
            if target:
                edges.add((url, "link", target))
                enqueue(target, depth + 1)

    checked = set()
    for start in redirects:
        chain, positions = [], {}
        target = start
        while target in redirects and target not in checked:
            if target in positions:
                cycle = chain[positions[target]:]
                finding("REDIRECT_LOOP", target, cycle + [target])
                break
            positions[target] = len(chain)
            chain.append(target)
            target = redirects[target]
        checked.update(chain)
    report["edges"] = [{"source": a, "type": b, "target": c} for a, b, c in sorted(edges)]
    return report
