"""Strongly typed Google Takeout Blogger Atom feed parser."""

import html
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

from sitebuilder.domain import ContentKind, PostStatus, WxrDocument

_ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "blogger": "http://schemas.google.com/blogger/2018",
}
_NON_SLUG_RE = re.compile(r"[^a-z0-9]+")


def normalize_title_key(title: str) -> str:
    """Normalize a post title for cross-platform (WordPress vs Blogger) deduplication."""
    return _NON_SLUG_RE.sub("", html.unescape(title).lower())


class BloggerParser:
    """Parses a Google Takeout Blogger Atom feed into typed WxrDocument records."""

    def parse(self, feed_path: Path) -> list[WxrDocument]:
        """Parse LIVE Blogger POST entries from feed_path."""
        if not feed_path.exists():
            return []
        tree = ET.parse(feed_path)
        root = tree.getroot()
        posts: list[WxrDocument] = []

        for idx, entry in enumerate(root.findall("atom:entry", _ATOM_NS), start=1):
            b_type = (entry.findtext("blogger:type", "", _ATOM_NS) or "").strip()
            b_status = (entry.findtext("blogger:status", "", _ATOM_NS) or "").strip()
            if b_type != "POST" or b_status != "LIVE":
                continue

            raw_title = (entry.findtext("atom:title", "", _ATOM_NS) or "").strip()
            title = html.unescape(raw_title) or f"Blogger Post {idx}"
            published_at = self._parse_iso(entry.findtext("atom:published", "", _ATOM_NS) or "")
            body_html = entry.findtext("atom:content", "", _ATOM_NS) or ""
            author = (entry.findtext("atom:author/atom:name", "", _ATOM_NS) or "").strip()
            tags = [
                cat.attrib["term"].strip()
                for cat in entry.findall("atom:category", _ATOM_NS)
                if cat.attrib.get("term", "").strip()
            ]
            slug = _NON_SLUG_RE.sub("-", title.lower()).strip("-") or f"blogger-{idx}"
            posts.append(
                WxrDocument(
                    post_id=100_000 + idx,
                    kind=ContentKind.POST,
                    status=PostStatus.PUBLISH,
                    title=title,
                    slug=slug,
                    published_at=published_at,
                    author=author,
                    categories=["travel"],
                    tags=tags,
                    body_html=body_html,
                )
            )
        posts.sort(key=lambda d: d.published_at, reverse=True)
        return posts

    def _parse_iso(self, raw: str) -> datetime:
        cleaned = raw.strip()
        if not cleaned:
            return datetime(2012, 1, 1, tzinfo=UTC)
        try:
            dt = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
            return dt.astimezone(UTC)
        except ValueError:
            return datetime(2012, 1, 1, tzinfo=UTC)
