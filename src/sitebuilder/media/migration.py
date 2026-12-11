"""End-to-end WordPress content and media migration orchestrator."""

import hashlib
from pathlib import Path
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup, Tag

from sitebuilder.config import SiteBuilderConfig
from sitebuilder.domain import (
    ContentDocument,
    ContentFrontmatter,
    ContentKind,
    MediaAuditReport,
    MediaResolution,
    MediaResolutionStatus,
    WxrDocument,
)
from sitebuilder.ingest import (
    BloggerParser,
    ContentCleaner,
    ContentStore,
    WxrParser,
    normalize_title_key,
)
from sitebuilder.media.catalog import MediaCatalog
from sitebuilder.media.optimizer import ImageOptimizer

_EXTERNAL_IMAGE_HOSTS = (
    "googleusercontent.com",
    "bp.blogspot.com",
    "blogspot.com",
    "files.wordpress.com",
)


class MigrationService:
    """Migrates WXR posts/pages to content/ and deduplicated optimized media to assets/."""

    def __init__(
        self,
        config: SiteBuilderConfig,
        parser: WxrParser,
        blogger_parser: BloggerParser,
        cleaner: ContentCleaner,
        store: ContentStore,
        optimizer: ImageOptimizer,
    ) -> None:
        self._config = config
        self._parser = parser
        self._blogger_parser = blogger_parser
        self._cleaner = cleaner
        self._store = store
        self._optimizer = optimizer

    def run(self, *, mirror_external: bool = False) -> MediaAuditReport:
        """Execute full WordPress + Blogger migration and return a typed MediaAuditReport."""
        export = self._parser.parse(self._config.paths.raw_wxr_path)
        media_dirs = [self._config.paths.raw_media_dir, *self._config.paths.extra_media_dirs]
        catalog = MediaCatalog.from_directories(media_dirs)
        attachment_urls = {att.post_id: att.url for att in export.attachments}

        existing_titles = {normalize_title_key(post.title) for post in export.posts}
        merged_posts = list(export.posts)
        blogger_feed = self._config.paths.raw_blogger_feed_path
        if blogger_feed is not None and blogger_feed.exists():
            for b_post in self._blogger_parser.parse(blogger_feed):
                if normalize_title_key(b_post.title) not in existing_titles:
                    merged_posts.append(b_post)
                    existing_titles.add(normalize_title_key(b_post.title))

        resolutions: list[MediaResolution] = []
        http_client = httpx.Client(timeout=15.0, follow_redirects=True) if mirror_external else None
        try:
            for wxr_doc in [*merged_posts, *export.pages]:
                doc, doc_resolutions = self._migrate_document(
                    wxr_doc=wxr_doc,
                    catalog=catalog,
                    attachment_urls=attachment_urls,
                    http_client=http_client,
                )
                self._store.write_document(doc)
                resolutions.extend(doc_resolutions)
        finally:
            if http_client is not None:
                http_client.close()

        return self._build_report(catalog, resolutions)

    def _migrate_document(
        self,
        wxr_doc: WxrDocument,
        catalog: MediaCatalog,
        attachment_urls: dict[int, str],
        http_client: httpx.Client | None,
    ) -> tuple[ContentDocument, list[MediaResolution]]:
        cleaned_html = self._cleaner.clean_html(wxr_doc.body_html)
        media_subdir = self._media_subdir_for(wxr_doc)
        rewritten_html, resolutions = self._rewrite_media_urls(
            html_content=cleaned_html,
            slug=wxr_doc.slug,
            media_subdir=media_subdir,
            catalog=catalog,
            http_client=http_client,
        )

        featured_image = self._resolve_featured_image(
            wxr_doc=wxr_doc,
            media_subdir=media_subdir,
            catalog=catalog,
            attachment_urls=attachment_urls,
            resolutions=resolutions,
        )
        excerpt = self._cleaner.build_excerpt(rewritten_html, wxr_doc.excerpt)
        frontmatter = ContentFrontmatter(
            title=wxr_doc.title,
            slug=wxr_doc.slug,
            kind=wxr_doc.kind,
            published_at=wxr_doc.published_at,
            author=wxr_doc.author or self._config.site.author_name,
            categories=wxr_doc.categories,
            tags=wxr_doc.tags,
            excerpt=excerpt,
            featured_image=featured_image,
            legacy_url=wxr_doc.legacy_link,
        )
        return ContentDocument(frontmatter=frontmatter, body_html=rewritten_html), resolutions

    def _rewrite_media_urls(
        self,
        html_content: str,
        slug: str,
        media_subdir: Path,
        catalog: MediaCatalog,
        http_client: httpx.Client | None,
    ) -> tuple[str, list[MediaResolution]]:
        soup = BeautifulSoup(html_content, "lxml")
        resolutions: list[MediaResolution] = []
        url_cache: dict[str, MediaResolution] = {}

        for tag_name, attr_name in (("img", "src"), ("source", "src"), ("video", "src")):
            for tag in soup.find_all(tag_name):
                if not isinstance(tag, Tag):
                    continue
                raw_val = tag.get(attr_name)
                if not isinstance(raw_val, str) or not raw_val.strip():
                    continue
                url = raw_val.strip()
                res = url_cache.get(url)
                if res is None:
                    res = self._resolve_single_url(url, slug, media_subdir, catalog, http_client)
                    url_cache[url] = res
                    resolutions.append(res)
                if res.resolved_web_path is not None:
                    tag[attr_name] = res.resolved_web_path
                    self._update_wrapping_link(tag, url, res.resolved_web_path)
                elif res.status in (
                    MediaResolutionStatus.BROKEN_LOCAL,
                    MediaResolutionStatus.BROKEN_EXTERNAL,
                ):
                    tag["data-broken-media"] = "true"

        body = soup.body
        rendered = body.decode_contents() if body is not None else str(soup)
        return rendered, resolutions

    def _resolve_single_url(
        self,
        url: str,
        slug: str,
        media_subdir: Path,
        catalog: MediaCatalog,
        http_client: httpx.Client | None,
    ) -> MediaResolution:
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        is_legacy_local = not host or self._config.site.legacy_domain in host
        is_known_blogger_host = any(h in host for h in _EXTERNAL_IMAGE_HOSTS)

        if is_legacy_local or is_known_blogger_host:
            asset = catalog.resolve_url(url)
            if asset is not None:
                exported = self._optimizer.export_asset(asset, media_subdir)
                if exported is None:
                    return MediaResolution(
                        source_slug=slug,
                        original_url=url,
                        status=MediaResolutionStatus.SKIPPED,
                        matched_local_path=asset.canonical_path,
                        note="Exceeded max_file_size_mb",
                    )
                return MediaResolution(
                    source_slug=slug,
                    original_url=url,
                    status=MediaResolutionStatus.RESOLVED_LOCAL,
                    resolved_web_path=self._to_web_path(exported),
                    matched_local_path=asset.canonical_path,
                )
            if is_legacy_local:
                return MediaResolution(
                    source_slug=slug,
                    original_url=url,
                    status=MediaResolutionStatus.BROKEN_LOCAL,
                    note="Not found in media exports",
                )

        if http_client is not None and is_known_blogger_host:
            return self._mirror_external_image(url, slug, media_subdir, http_client)

        return MediaResolution(
            source_slug=slug,
            original_url=url,
            status=MediaResolutionStatus.EXTERNAL_LIVE,
            resolved_web_path=url,
            note="External URL retained without mirroring",
        )

    def _mirror_external_image(
        self,
        url: str,
        slug: str,
        media_subdir: Path,
        http_client: httpx.Client,
    ) -> MediaResolution:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]
        target = media_subdir / f"ext-{digest}.webp"
        if target.exists():
            return MediaResolution(
                source_slug=slug,
                original_url=url,
                status=MediaResolutionStatus.MIRRORED_EXTERNAL,
                resolved_web_path=self._to_web_path(target),
            )
        try:
            resp = http_client.get(url)
            if resp.status_code != 200 or not resp.content:
                return MediaResolution(
                    source_slug=slug,
                    original_url=url,
                    status=MediaResolutionStatus.BROKEN_EXTERNAL,
                    note=f"HTTP {resp.status_code}",
                )
            exported = self._optimizer.export_bytes_as_webp(resp.content, target)
            return MediaResolution(
                source_slug=slug,
                original_url=url,
                status=MediaResolutionStatus.MIRRORED_EXTERNAL,
                resolved_web_path=self._to_web_path(exported),
            )
        except (httpx.HTTPError, OSError) as exc:
            return MediaResolution(
                source_slug=slug,
                original_url=url,
                status=MediaResolutionStatus.BROKEN_EXTERNAL,
                note=str(exc)[:120],
            )

    def _resolve_featured_image(
        self,
        wxr_doc: WxrDocument,
        media_subdir: Path,
        catalog: MediaCatalog,
        attachment_urls: dict[int, str],
        resolutions: list[MediaResolution],
    ) -> str | None:
        if wxr_doc.featured_attachment_id is not None:
            att_url = attachment_urls.get(wxr_doc.featured_attachment_id)
            if att_url:
                asset = catalog.resolve_url(att_url)
                if asset is not None:
                    exported = self._optimizer.export_asset(asset, media_subdir)
                    if exported is not None:
                        return self._to_web_path(exported)
        for res in resolutions:
            if res.resolved_web_path and res.resolved_web_path.endswith((".webp", ".jpg", ".png")):
                return res.resolved_web_path
        return None

    def _update_wrapping_link(self, tag: Tag, original_url: str, web_path: str) -> None:
        parent = tag.parent
        if not isinstance(parent, Tag) or parent.name != "a":
            return
        href = parent.get("href")
        if isinstance(href, str) and (
            href.strip() == original_url or self._config.site.legacy_domain in href
        ):
            parent["href"] = web_path

    def _media_subdir_for(self, wxr_doc: WxrDocument) -> Path:
        base = self._config.paths.assets_dir / "media"
        if wxr_doc.kind == ContentKind.POST:
            return base / wxr_doc.published_at.strftime("%Y") / wxr_doc.slug
        return base / "pages" / wxr_doc.slug

    def _to_web_path(self, exported_path: Path) -> str:
        rel = exported_path.relative_to(self._config.paths.assets_dir)
        return f"/assets/{rel.as_posix()}"

    def _build_report(
        self,
        catalog: MediaCatalog,
        resolutions: list[MediaResolution],
    ) -> MediaAuditReport:
        media_root = self._config.paths.assets_dir / "media"
        opt_bytes = (
            sum(p.stat().st_size for p in media_root.rglob("*") if p.is_file())
            if media_root.exists()
            else 0
        )
        resolved_local = sum(
            1 for r in resolutions if r.status == MediaResolutionStatus.RESOLVED_LOCAL
        )
        mirrored = sum(
            1 for r in resolutions if r.status == MediaResolutionStatus.MIRRORED_EXTERNAL
        )
        broken_local = [r for r in resolutions if r.status == MediaResolutionStatus.BROKEN_LOCAL]
        broken_ext = [r for r in resolutions if r.status == MediaResolutionStatus.BROKEN_EXTERNAL]
        return MediaAuditReport(
            raw_file_count=catalog.raw_file_count,
            unique_file_count=catalog.unique_file_count,
            raw_total_bytes=catalog.raw_total_bytes,
            unique_total_bytes=catalog.unique_total_bytes,
            optimized_total_bytes=opt_bytes,
            resolved_local_count=resolved_local,
            mirrored_external_count=mirrored,
            broken_local_count=len(broken_local),
            broken_external_count=len(broken_ext),
            broken_items=[*broken_local, *broken_ext],
        )
