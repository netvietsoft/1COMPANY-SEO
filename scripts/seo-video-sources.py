"""Inventory listed videos and a bounded sample of public channels in Task Learning.

Usage: python scripts/seo-video-sources.py --output RESOURES/seo-media/new-inventory.json
The output contains chapter candidates and access status, never a claim of learning.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata
from urllib.parse import parse_qs, quote_plus, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CURL = shutil.which("curl.exe") or shutil.which("curl")
YT = "https://www.youtube.com"
TOPIC = re.compile(
    r"search console|app store|google play|search engine|organic traffic|keyword|game marketing|"
    r"steam page|thumbnail|impressions|analytics|click.through|retention|discoverability|"
    r"\b(?:seo|aso|geo|aeo|indexing|crawling|sitemap|ctr)\b", re.I
)
ADDITIONAL_NAMED_CHANNELS = ["Holistic SEO", "Crawling Mondays"]
# Verified against outbound links published on these owners' own sites.
PUBLISHER_CHANNELS = {
    "GTV SEO": ("https://gtvseo.com/", "/channel/UCj4C0vUfThkC_ul47dZbybw"),
    "SEODO": ("https://seodo.vn/", "/c/seodo"),
    "AppTweak ASO": ("https://www.apptweak.com/", "/channel/UCZUg9QTOHBdasciePfwnwFg"),
    "SplitMetrics": ("https://splitmetrics.com/", "/channel/UCPcUvTk791dYPDeVVlpveGg"),
    "GameAnalytics": ("https://www.gameanalytics.com/", "/@Gameanalytics"),
    "Holistic SEO": ("https://www.holisticseo.digital/", "/channel/UCXTg_CjVldLQ1RH8jxTTqiw"),
    "@Gdconf": ("https://gdconf.com/", "/channel/UC0JB7TSe49lg56u6qH8y_MQ"),
}


def public_json(url, symbol):
    proc = subprocess.run(
        [CURL, "--fail", "-LsS", "--max-time", "16", "--max-filesize", "12000000", url],
        capture_output=True, timeout=21,
    )
    if proc.returncode:
        raise ValueError(f"HTTP transport curl {proc.returncode}")
    page = proc.stdout.decode("utf8", errors="replace")
    marker = re.search(r"var\s+" + symbol + r"\s*=\s*", page)
    if not marker:
        raise ValueError(f"Missing {symbol} in public HTML")
    return json.JSONDecoder().raw_decode(page[marker.end():])[0]


def nodes(tree, key):
    if isinstance(tree, dict):
        if key in tree:
            yield tree[key]
        for item in tree.values():
            yield from nodes(item, key)
    elif isinstance(tree, list):
        for item in tree:
            yield from nodes(item, key)


def norm(text):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", text).lower())


def sources():
    # Preserve line references even when multiple names point to the same channel.
    result = {}
    for file in sorted((ROOT / "Task Learning").glob("*.txt")):
        for n, line in enumerate(file.read_text(encoding="utf-8-sig").splitlines(), 1):
            for raw in re.findall(r"https?://(?:www\.)?(?:youtu\.be|youtube\.com)/[^\s)\]>]+", line):
                u = urlsplit(raw.rstrip(".,;"))
                p = u.path.rstrip("/")
                if p in ("/creators", "/"):
                    continue
                video = None
                if u.hostname in ("youtu.be", "www.youtu.be") or p.startswith(("/shorts/", "/live/", "/embed/")):
                    video = p.split("/")[-1]
                elif p == "/watch":
                    video = parse_qs(u.query).get("v", [None])[0]
                if video and re.fullmatch(r"[\w-]{11}", video):
                    key = "video:" + video
                    normalized = YT + "/watch?v=" + video
                elif p == "/results":
                    name = parse_qs(u.query)["search_query"][0]
                    key = "search:" + name.lower()
                    normalized = YT + p + "?search_query=" + quote_plus(name)
                else:
                    key = p.removesuffix("/videos").removeprefix("/c/").strip("/@").lower()
                    normalized = YT + p.removesuffix("/videos")
                item = result.setdefault(key, {"source": normalized, "references": []})
                item["references"].append(f"{file.name}:{n}")
    named_list = ROOT / "Task Learning" / "chanel.txt"
    if named_list.exists():
        for n, line in enumerate(named_list.read_text(encoding="utf-8-sig").splitlines(), 1):
            for name in ADDITIONAL_NAMED_CHANNELS:
                if name.lower() in line.lower():
                    url = YT + "/results?search_query=" + quote_plus(name)
                    entry = result.setdefault("search:" + name.lower(), {"source": url, "references": []})
                    entry["references"].append(f"chanel.txt:{n}")
    return list(result.values())


def select_channel(query):
    if query == "Indie Game Marketing Steam":
        raise ValueError("Topic search; input does not identify a publisher")
    p = public_json(YT + "/results?search_query=" + quote_plus(query) + "&sp=EgIQAg%253D%253D&hl=en", "ytInitialData")
    expected = re.sub(r"\s+(aso|seo)$", "", query, flags=re.I)
    matches = []
    for ch in nodes(p.get("contents", {}), "channelRenderer"):
        title = ch["title"]["simpleText"]
        if norm(title) in (norm(query), norm(expected)):
            matches.append(ch["channelId"])
    if len(set(matches)) != 1:
        raise ValueError("Identity unverified in channel search")
    return YT + "/channel/" + matches[0]


def inspect(item):
    row = dict(item, status="discovery_pending")
    try:
        url = row["source"]
        if urlsplit(url).path == "/watch":
            row["watch_url"] = url
            return player_status(row)
        query = parse_qs(urlsplit(url).query).get("search_query", [None])[0]
        reference = PUBLISHER_CHANNELS.get(query or urlsplit(url).path.strip("/"))
        if reference:
            row["identity_evidence"] = reference[0]
            url = YT + reference[1]
        elif query:
            url = select_channel(query)
        p = public_json(url + "/videos?hl=en", "ytInitialData")
        channel = p["metadata"]["channelMetadataRenderer"]
        row.update(channel_id=channel["externalId"], channel=channel["title"])
        vids = []
        for lockup in nodes(p.get("contents", {}), "lockupViewModel"):
            vid = lockup.get("contentId", "")
            if not re.fullmatch(r"[\w-]{11}", vid):
                continue
            title = lockup.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {}).get("content", "")
            if title:
                vids.append((len(TOPIC.findall(title)), vid, title))
        row["titles_screened"] = len(vids)
        if not vids or not max(x[0] for x in vids):
            row["status"] = "no_topic_match_in_first_page"
            return row
        _, vid, title = max(vids, key=lambda x: x[0])
        row.update(watch_url=YT + "/watch?v=" + vid, title=title)
        return player_status(row)
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
        row["detail"] = str(exc)
    return row


def player_status(row):
    player = public_json(row["watch_url"] + "&hl=en", "ytInitialPlayerResponse")
    details = player.get("videoDetails", {})
    if details.get("title"):
        row["title"] = details["title"]
    if details.get("channelId"):
        row.update(channel_id=details["channelId"], channel=details.get("author", ""))
    play = player.get("playabilityStatus", {})
    status = play.get("status", "UNKNOWN")
    row.update(status="media_pending" if status == "OK" else "player_" + status.lower(),
               player_reason=play.get("reason", "")[:250])
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not CURL:
        parser.error("curl is required")
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(inspect, sources()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    artifact = {"checked_at": datetime.now(timezone.utc).isoformat(), "sources": rows}
    args.output.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
