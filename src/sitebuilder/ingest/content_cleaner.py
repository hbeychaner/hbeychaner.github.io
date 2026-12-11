"""WordPress HTML and shortcode cleaner with excerpt and media URL extraction."""

import html
import re
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup, Comment, Tag

_CAPTION_RE = re.compile(r"\[caption[^\]]*\](.*?)\[/caption\]", re.DOTALL | re.IGNORECASE)
_EMBED_RE = re.compile(r"\[embed[^\]]*\](.*?)\[/embed\]", re.DOTALL | re.IGNORECASE)
_VIDEO_RE = re.compile(r"\[video([^\]]*)\](?:.*?\[/video\])?", re.DOTALL | re.IGNORECASE)
_PIRATE_FORMS_RE = re.compile(r"\[pirate_forms[^\]]*\]", re.IGNORECASE)
_SITEORIGIN_RE = re.compile(r"\[siteorigin_widget[^\]]*\].*?\[/siteorigin_widget\]", re.DOTALL)
_MP4_ATTR_RE = re.compile(r'mp4=["\']([^"\']+)["\']', re.IGNORECASE)
_WHITESPACE_RE = re.compile(r"\s+")
_BLANK_LINES_RE = re.compile(r"\n{3,}")
_BLOCK_TAG_START_RE = re.compile(
    r"^\s*<(?:p|div|figure|blockquote|ul|ol|li|h[1-6]|table|hr|pre|iframe|video|section|article)\b",
    re.IGNORECASE,
)


class ContentCleaner:
    """Cleans WordPress HTML/shortcodes into semantic HTML and extracts metadata."""

    def clean_html(self, raw_html: str) -> str:
        """Convert WordPress shortcodes and legacy markup into clean semantic HTML."""
        text = raw_html.replace("\r\n", "\n").replace("\r", "\n")
        text = _CAPTION_RE.sub(self._replace_caption, text)
        text = _EMBED_RE.sub(self._replace_embed, text)
        text = _VIDEO_RE.sub(self._replace_video, text)
        text = _PIRATE_FORMS_RE.sub("", text)
        text = _SITEORIGIN_RE.sub("", text)

        soup = BeautifulSoup(text, "lxml")
        for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
            comment.extract()

        # Strip legacy Blogger/WordPress inline colors and font overrides so template CSS governs.
        for tag in soup.find_all(True):
            if not isinstance(tag, Tag):
                continue
            for attr in ("style", "color", "bgcolor", "face", "align"):
                tag.attrs.pop(attr, None)

        for img in soup.find_all("img"):
            if not isinstance(img, Tag):
                continue
            img["loading"] = "lazy"
            img["decoding"] = "async"
            for attr in ("width", "height", "srcset", "sizes"):
                img.attrs.pop(attr, None)

        body = soup.body
        inner = body.decode_contents() if body is not None else str(soup)
        return self._autop(inner.strip())

    def build_excerpt(
        self,
        cleaned_html: str,
        explicit_excerpt: str = "",
        max_chars: int = 220,
    ) -> str:
        """Build a clean plain-text excerpt from explicit excerpt or body HTML."""
        source = explicit_excerpt.strip() or cleaned_html
        plain = BeautifulSoup(source, "lxml").get_text(" ", strip=True)
        plain = _WHITESPACE_RE.sub(" ", html.unescape(plain)).strip()
        if len(plain) <= max_chars:
            return plain
        clipped = plain[:max_chars].rsplit(" ", 1)[0].rstrip(".,;:")
        return f"{clipped}…"

    def extract_media_urls(self, html_content: str) -> list[str]:
        """Extract all image and video source URLs from HTML content."""
        soup = BeautifulSoup(html_content, "lxml")
        urls: list[str] = []
        seen: set[str] = set()
        for tag_name, attr_name in (("img", "src"), ("source", "src"), ("video", "src")):
            for tag in soup.find_all(tag_name):
                if not isinstance(tag, Tag):
                    continue
                val = tag.get(attr_name)
                if isinstance(val, str):
                    cleaned = val.strip()
                    if cleaned and cleaned not in seen:
                        seen.add(cleaned)
                        urls.append(cleaned)
        return urls

    def _replace_caption(self, match: re.Match[str]) -> str:
        inner = match.group(1).strip()
        soup = BeautifulSoup(inner, "lxml")
        img = soup.find("img")
        if not isinstance(img, Tag):
            return inner
        parent = img.parent
        media_tag: Tag = parent if isinstance(parent, Tag) and parent.name == "a" else img
        media_html = str(media_tag)
        media_tag.extract()
        caption_text = _WHITESPACE_RE.sub(" ", soup.get_text(" ", strip=True)).strip()
        if caption_text:
            escaped = html.escape(caption_text)
            return (
                f'<figure class="post-figure">{media_html}'
                f"<figcaption>{escaped}</figcaption></figure>"
            )
        return f'<figure class="post-figure">{media_html}</figure>'

    def _replace_embed(self, match: re.Match[str]) -> str:
        url = match.group(1).strip()
        video_id = self._extract_youtube_id(url)
        if video_id:
            allow_attrs = (
                "accelerometer; autoplay; clipboard-write; "
                "encrypted-media; gyroscope; picture-in-picture"
            )
            return (
                '<div class="video-embed">'
                f'<iframe src="https://www.youtube-nocookie.com/embed/{video_id}" '
                'title="Embedded YouTube video" loading="lazy" '
                f'allow="{allow_attrs}" '
                "allowfullscreen></iframe></div>"
            )
        safe_url = html.escape(url, quote=True)
        return (
            f'<p><a href="{safe_url}" rel="noopener noreferrer" target="_blank">{safe_url}</a></p>'
        )

    def _replace_video(self, match: re.Match[str]) -> str:
        attrs = match.group(1)
        mp4_match = _MP4_ATTR_RE.search(attrs)
        if not mp4_match:
            return ""
        src = html.escape(mp4_match.group(1).strip(), quote=True)
        return (
            '<figure class="post-video">'
            f'<video controls preload="metadata"><source src="{src}" type="video/mp4"></video>'
            "</figure>"
        )

    def _extract_youtube_id(self, url: str) -> str | None:
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        if "youtu.be" in host:
            vid = parsed.path.lstrip("/").split("/")[0]
            return vid or None
        if "youtube.com" in host:
            if parsed.path.startswith("/embed/"):
                return parsed.path.split("/embed/", 1)[1].split("/")[0] or None
            qs = parse_qs(parsed.query)
            values = qs.get("v")
            return values[0] if values else None
        return None

    def _autop(self, content: str) -> str:
        """Wrap bare double-newline separated paragraphs like WordPress wpautop."""
        if not content:
            return ""
        chunks = _BLANK_LINES_RE.sub("\n\n", content).split("\n\n")
        wrapped: list[str] = []
        for chunk in chunks:
            part = chunk.strip()
            if not part:
                continue
            if _BLOCK_TAG_START_RE.match(part):
                wrapped.append(part)
            else:
                wrapped.append(f"<p>{part}</p>")
        return "\n\n".join(wrapped)
