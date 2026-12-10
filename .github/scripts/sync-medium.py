"""Sync Medium posts into Hugo stub pages under content/posts/.

Each Medium article becomes a Markdown file whose front matter carries the
title, date, summary, tags, cover image and the canonical Medium URL. The site
templates link those entries straight to Medium.

Notes:
* Medium's RSS feed only exposes the ~10 most recent posts. Older synced files
  are left untouched, so the archive keeps growing.
* Posts are matched by Medium's post id (the guid), so renaming an article on
  Medium updates the existing file instead of creating a duplicate. The file
  name (and thus the site URL) stays stable.
* A synced file is only rewritten when its generated content changes.
* Add `mediumSync: false` to a file's front matter to stop the sync from ever
  overwriting it (e.g. after hand-editing).

Standard library only, so the workflow needs no `pip install`.
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

CONTENT_NS = "{http://purl.org/rss/1.0/modules/content/}encoded"
SUMMARY_MAX_CHARS = 220

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = REPOSITORY_ROOT / "content" / "posts"


class _ArticleParser(HTMLParser):
    """Collects paragraph text and the first image from Medium's article HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.paragraphs: list[str] = []
        self.first_image: str | None = None
        self.first_image_alt: str = ""
        self._in_p = 0
        self._skip = 0  # inside <figure>/<figcaption>/<pre>
        self._buffer: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("figure", "figcaption", "pre"):
            self._skip += 1
        elif tag == "p" and not self._skip:
            self._in_p += 1
            self._buffer = []
        elif tag == "img" and self.first_image is None:
            src = attrs.get("src") or ""
            # Medium appends a 1x1 tracking pixel ("/_/stat?...") to every post.
            if src.startswith("http") and "/_/stat" not in src:
                self.first_image = src
                self.first_image_alt = attrs.get("alt") or ""

    def handle_endtag(self, tag):
        if tag in ("figure", "figcaption", "pre") and self._skip:
            self._skip -= 1
        elif tag == "p" and self._in_p:
            self._in_p -= 1
            text = re.sub(r"\s+", " ", "".join(self._buffer)).strip()
            if text:
                self.paragraphs.append(text)

    def handle_data(self, data):
        if self._in_p and not self._skip:
            self._buffer.append(data)


def clean_url(url: str) -> str:
    """Drop Medium's ?source=rss-... tracking query and any fragment."""
    parts = urlsplit(url.strip())
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def medium_id(guid: str, link: str) -> str:
    """Medium guids look like https://medium.com/p/<id>; links end in -<id>."""
    for candidate in (guid, clean_url(link)):
        match = re.search(r"(?:/p/|-)([0-9a-f]{8,16})$", candidate)
        if match:
            return match.group(1)
    return clean_url(link)


def make_summary(paragraphs: list[str], fallback_html: str) -> str:
    text = " ".join(paragraphs)
    if not text:
        text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fallback_html))).strip()
    if len(text) <= SUMMARY_MAX_CHARS:
        return text
    cut = text[:SUMMARY_MAX_CHARS].rsplit(" ", 1)[0].rstrip(",;:.-–— ")
    return cut + "…"


def slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def format_date(pub_date: str) -> str:
    try:
        return parsedate_to_datetime(pub_date).isoformat()
    except (TypeError, ValueError):
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def read_front_matter_value(text: str, key: str) -> str | None:
    match = re.search(rf'^{key}:\s*["\']?([^"\'\n]+)', text, re.MULTILINE)
    return match.group(1).strip() if match else None


def index_existing_posts() -> dict[str, Path]:
    """Map Medium id -> existing file, so renamed articles update in place."""
    index: dict[str, Path] = {}
    for path in OUTPUT_DIR.glob("*.md"):
        text = path.read_text(encoding="utf-8")
        post_id = read_front_matter_value(text, "mediumId")
        if not post_id:
            # Files written by the old script only had externalUrl.
            url = read_front_matter_value(text, "externalUrl")
            post_id = medium_id("", url) if url else None
        if post_id:
            index[post_id] = path
    return index


def render(item: dict) -> str:
    q = lambda value: json.dumps(value, ensure_ascii=False)  # noqa: E731 - YAML-safe quoting
    lines = [
        "---",
        f"title: {q(item['title'])}",
        f"date: {item['date']}",
        f"description: {q(item['summary'])}",
        f"summary: {q(item['summary'])}",
    ]
    if item["tags"]:
        lines.append("tags: [" + ", ".join(q(t) for t in item["tags"]) + "]")
    lines += [
        "draft: false",
        f"mediumId: {q(item['id'])}",
        f"externalUrl: {q(item['url'])}",
        f"canonicalURL: {q(item['url'])}",
        "robotsNoIndex: true",  # the stub redirects to Medium; index the original
        "sitemap:",
        "  disable: true",
    ]
    if item["image"]:
        lines += [
            "cover:",
            f"  image: {q(item['image'])}",
            f"  alt: {q(item['image_alt'] or item['title'])}",
            "  hiddenInSingle: true",
            "  hiddenInList: true",  # keeps cards compact; still used for link previews
        ]
    lines += [
        "ShowReadingTime: false",
        "ShowShareButtons: false",
        "---",
        "",
        "This article was originally published on Medium.",
        "",
        f"**[Read the full article on Medium →]({item['url']})**",
        "",
    ]
    return "\n".join(lines)


def fetch_feed(username: str) -> bytes:
    url = f"https://medium.com/feed/@{username}"
    print(f"Fetching {url}")
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (compatible; HugoMediumSync/2.0)"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def main() -> int:
    username = os.environ.get("MEDIUM_USERNAME", "").strip().lstrip("@")
    if not username:
        print("ERROR: MEDIUM_USERNAME is required", file=sys.stderr)
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_feed(username)

    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        print(f"ERROR: Medium response is not valid RSS: {error}", file=sys.stderr)
        print(data[:300], file=sys.stderr)
        return 1

    items = root.findall("./channel/item")
    print(f"Found {len(items)} posts in feed")

    existing = index_existing_posts()
    written = skipped = unchanged = 0

    for node in items:
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        if not title or not link:
            print("Skipping item without title or link")
            continue

        body = node.findtext(CONTENT_NS) or node.findtext("description") or ""
        parser = _ArticleParser()
        parser.feed(body)

        item = {
            "title": title,
            "url": clean_url(link),
            "id": medium_id((node.findtext("guid") or "").strip(), link),
            "date": format_date((node.findtext("pubDate") or "").strip()),
            # The article body repeats the title as its first heading, never in a <p>.
            "summary": make_summary(parser.paragraphs, body),
            "tags": sorted({(c.text or "").strip().lower() for c in node.findall("category")} - {""}),
            "image": parser.first_image,
            "image_alt": parser.first_image_alt,
        }

        path = existing.get(item["id"])
        if path is None:
            slug = slugify(title) or item["id"]
            path = OUTPUT_DIR / f"{slug}.md"
            if path.exists():  # an unrelated post already uses this slug
                path = OUTPUT_DIR / f"{slug}-{item['id']}.md"

        if path.exists():
            current = path.read_text(encoding="utf-8")
            if re.search(r"^mediumSync:\s*false\s*$", current, re.MULTILINE):
                print(f"Locked (mediumSync: false): {path.name}")
                skipped += 1
                continue
        else:
            current = None

        content = render(item)
        if content == current:
            unchanged += 1
            continue

        path.write_text(content, encoding="utf-8")
        written += 1
        print(f"{'Updated' if current else 'Added'}: {title} -> {path.relative_to(REPOSITORY_ROOT)}")

    print(f"Done: {written} written, {unchanged} unchanged, {skipped} locked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
