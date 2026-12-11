"""Strongly typed WordPress WXR 1.2 XML parser."""

import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

from sitebuilder.domain import (
    ContentKind,
    PostStatus,
    WxrAttachment,
    WxrDocument,
    WxrExport,
)

_XML_NS = {
    "wp": "http://wordpress.org/export/1.2/",
    "content": "http://purl.org/rss/1.0/modules/content/",
    "excerpt": "http://wordpress.org/export/1.2/excerpt/",
    "dc": "http://purl.org/dc/elements/1.1/",
}
_THUMBNAIL_META_KEY = "_thumbnail_id"
_NON_SLUG_RE = re.compile(r"[^a-z0-9]+")


class WxrParser:
    """Parses a WordPress WXR export file into typed domain models."""

    def parse(self, wxr_path: Path, *, include_drafts: bool = False) -> WxrExport:
        """Parse WXR XML into posts, pages, and attachments."""
        tree = ET.parse(wxr_path)
        root = tree.getroot()
        channel = root.find("channel")
        if channel is None:
            raise ValueError(f"Missing <channel> element in WXR file: {wxr_path}")

        site_title = (channel.findtext("title") or "").strip()
        site_link = (channel.findtext("link") or "").strip()

        posts: list[WxrDocument] = []
        pages: list[WxrDocument] = []
        attachments: list[WxrAttachment] = []

        for item in channel.findall("item"):
            raw_type = (item.findtext("wp:post_type", "", _XML_NS) or "").strip()
            if raw_type == ContentKind.ATTACHMENT:
                attachment = self._parse_attachment(item)
                if attachment is not None:
                    attachments.append(attachment)
                continue

            if raw_type not in (ContentKind.POST, ContentKind.PAGE):
                continue

            status = self._parse_status(item.findtext("wp:status", "", _XML_NS) or "")
            if status != PostStatus.PUBLISH and not (include_drafts and status == PostStatus.DRAFT):
                continue

            doc = self._parse_document(item, ContentKind(raw_type), status)
            if doc.kind == ContentKind.POST:
                posts.append(doc)
            else:
                pages.append(doc)

        posts.sort(key=lambda d: d.published_at, reverse=True)
        pages.sort(key=lambda d: d.slug)
        return WxrExport(
            site_title=site_title,
            site_link=site_link,
            posts=posts,
            pages=pages,
            attachments=attachments,
        )

    def _parse_attachment(self, item: ET.Element) -> WxrAttachment | None:
        url = (item.findtext("wp:attachment_url", "", _XML_NS) or "").strip()
        if not url:
            return None
        post_id = self._parse_int(item.findtext("wp:post_id", "0", _XML_NS))
        parent_id = self._parse_int(item.findtext("wp:post_parent", "0", _XML_NS))
        title = (item.findtext("title") or "").strip()
        filename = Path(urlparse(url).path).name
        return WxrAttachment(
            post_id=post_id,
            title=title,
            url=url,
            filename=filename,
            post_parent=parent_id,
        )

    def _parse_document(
        self,
        item: ET.Element,
        kind: ContentKind,
        status: PostStatus,
    ) -> WxrDocument:
        post_id = self._parse_int(item.findtext("wp:post_id", "0", _XML_NS))
        title = (item.findtext("title") or "").strip() or f"Untitled {post_id}"
        raw_slug = (item.findtext("wp:post_name", "", _XML_NS) or "").strip()
        slug = self._normalize_slug(raw_slug or title, post_id)
        published_at = self._parse_date(
            item.findtext("wp:post_date_gmt", "", _XML_NS)
            or item.findtext("wp:post_date", "", _XML_NS)
            or ""
        )
        author = (item.findtext("dc:creator", "", _XML_NS) or "").strip()
        body_html = item.findtext("content:encoded", "", _XML_NS) or ""
        excerpt = (item.findtext("excerpt:encoded", "", _XML_NS) or "").strip()
        legacy_link = (item.findtext("link") or "").strip()

        categories: list[str] = []
        tags: list[str] = []
        for cat in item.findall("category"):
            text = (cat.text or "").strip()
            if not text:
                continue
            domain = cat.attrib.get("domain", "")
            if domain == "category" and text not in categories:
                categories.append(text)
            elif domain == "post_tag" and text not in tags:
                tags.append(text)

        featured_id = self._extract_thumbnail_id(item)
        return WxrDocument(
            post_id=post_id,
            kind=kind,
            status=status,
            title=title,
            slug=slug,
            published_at=published_at,
            author=author,
            categories=categories,
            tags=tags,
            body_html=body_html,
            excerpt=excerpt,
            legacy_link=legacy_link,
            featured_attachment_id=featured_id,
        )

    def _extract_thumbnail_id(self, item: ET.Element) -> int | None:
        for meta in item.findall("wp:postmeta", _XML_NS):
            key = (meta.findtext("wp:meta_key", "", _XML_NS) or "").strip()
            if key == _THUMBNAIL_META_KEY:
                raw_val = (meta.findtext("wp:meta_value", "", _XML_NS) or "").strip()
                if raw_val.isdigit():
                    return int(raw_val)
        return None

    def _parse_status(self, raw: str) -> PostStatus:
        cleaned = raw.strip().lower()
        for member in PostStatus:
            if member.value == cleaned:
                return member
        return PostStatus.OTHER

    def _parse_date(self, raw: str) -> datetime:
        cleaned = raw.strip()
        if not cleaned or cleaned.startswith("0000-00-00"):
            return datetime(2012, 1, 1, tzinfo=UTC)
        try:
            dt = datetime.strptime(cleaned, "%Y-%m-%d %H:%M:%S")
            return dt.replace(tzinfo=UTC)
        except ValueError:
            return datetime(2012, 1, 1, tzinfo=UTC)

    def _parse_int(self, raw: str | None) -> int:
        if raw and raw.strip().lstrip("-").isdigit():
            return int(raw.strip())
        return 0

    def _normalize_slug(self, raw: str, post_id: int) -> str:
        slug = _NON_SLUG_RE.sub("-", raw.lower()).strip("-")
        return slug or f"post-{post_id}"
