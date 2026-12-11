"""Jinja2 static site renderer for the HTML5 UP Dimension hub and Travel Acorn blog."""

import json
import math
import shutil
from collections import Counter
from datetime import UTC, datetime
from email.utils import format_datetime
from pathlib import Path

from bs4 import BeautifulSoup
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pydantic import BaseModel

from sitebuilder.config import SiteBuilderConfig
from sitebuilder.domain import ContentDocument, ContentKind
from sitebuilder.ingest import ContentStore
from sitebuilder.render.project_loader import ProjectLoader

_WORDS_PER_MINUTE = 220


class PostView(BaseModel):
    """Template view model for a rendered blog post."""

    title: str
    slug: str
    url: str
    year: str
    iso_date: str
    date_display: str
    rfc822_date: str
    excerpt: str
    featured_image: str | None
    categories: list[str]
    tags: list[str]
    reading_minutes: int
    body_html: str


class BuildSummary(BaseModel):
    """Summary metrics produced by SiteRenderer.build()."""

    post_count: int
    page_count: int
    project_count: int
    dist_dir: Path


class SiteRenderer:
    """Renders content/, projects.yaml, and Dimension templates into dist/."""

    def __init__(
        self,
        config: SiteBuilderConfig,
        store: ContentStore,
        project_loader: ProjectLoader,
    ) -> None:
        self._config = config
        self._store = store
        self._project_loader = project_loader

    def build(self) -> BuildSummary:
        """Render the complete static site into config.paths.dist_dir."""
        dist = self._config.paths.dist_dir
        if dist.exists():
            shutil.rmtree(dist)
        dist.mkdir(parents=True, exist_ok=True)

        env = Environment(
            loader=FileSystemLoader(str(self._config.paths.templates_dir)),
            autoescape=select_autoescape(enabled_extensions=("html", "xml")),
        )

        raw_posts = self._store.load_all(ContentKind.POST)
        raw_pages = self._store.load_all(ContentKind.PAGE)
        projects = self._project_loader.load(self._config.paths.content_dir / "projects.yaml")

        post_views = [self._to_post_view(doc) for doc in raw_posts]
        cv_page = next((p for p in raw_pages if p.frontmatter.slug == "cv"), None)
        has_cv_pdf = self._copy_static_assets(dist)

        years = sorted({p.year for p in post_views}, reverse=True)
        year_span = (
            f"{years[-1]}\u2013{years[0]}" if len(years) >= 2 else (years[0] if years else "")
        )
        tag_counts: Counter[str] = Counter()
        for post in post_views:
            tag_counts.update(post.tags)
        top_tags = [tag for tag, _ in tag_counts.most_common(60)]
        current_year = datetime.now(tz=UTC).year

        self._render_file(
            env,
            "index.html",
            dist / "index.html",
            site=self._config.site,
            featured_posts=post_views[:6],
            total_posts=len(post_views),
            year_span=year_span,
            projects=projects.projects,
            cv_page=cv_page,
            has_cv_pdf=has_cv_pdf,
            current_year=current_year,
        )

        blog_dir = dist / "blog"
        blog_dir.mkdir(parents=True, exist_ok=True)
        self._render_file(
            env,
            "blog_index.html",
            blog_dir / "index.html",
            site=self._config.site,
            posts=post_views,
            total_posts=len(post_views),
            year_span=year_span,
            years=years,
            top_tags=top_tags,
            current_year=current_year,
        )

        search_index = [
            {
                "title": p.title,
                "url": p.url,
                "year": p.year,
                "date": p.date_display,
                "tags": p.tags,
                "excerpt": p.excerpt,
            }
            for p in post_views
        ]
        (blog_dir / "search-index.json").write_text(
            json.dumps(search_index, ensure_ascii=False),
            encoding="utf-8",
        )

        for idx, post in enumerate(post_views):
            next_post = post_views[idx - 1] if idx > 0 else None
            prev_post = post_views[idx + 1] if idx + 1 < len(post_views) else None
            post_dir = blog_dir / post.year / post.slug
            post_dir.mkdir(parents=True, exist_ok=True)
            self._render_file(
                env,
                "post.html",
                post_dir / "index.html",
                site=self._config.site,
                post=post,
                prev_post=prev_post,
                next_post=next_post,
                current_year=current_year,
            )

        self._render_file(
            env,
            "404.html",
            dist / "404.html",
            site=self._config.site,
            current_year=current_year,
        )
        self._render_file(
            env,
            "feed.xml",
            dist / "feed.xml",
            site=self._config.site,
            posts=post_views[:30],
        )
        self._render_file(
            env,
            "sitemap.xml",
            dist / "sitemap.xml",
            site=self._config.site,
            posts=post_views,
        )

        return BuildSummary(
            post_count=len(post_views),
            page_count=len(raw_pages),
            project_count=len(projects.projects),
            dist_dir=dist,
        )

    def _to_post_view(self, doc: ContentDocument) -> PostView:
        fm = doc.frontmatter
        year = fm.published_at.strftime("%Y")
        plain = BeautifulSoup(doc.body_html, "lxml").get_text(" ", strip=True)
        words = len(plain.split())
        reading_minutes = max(1, math.ceil(words / _WORDS_PER_MINUTE))
        return PostView(
            title=fm.title,
            slug=fm.slug,
            url=f"/blog/{year}/{fm.slug}/",
            year=year,
            iso_date=fm.published_at.strftime("%Y-%m-%d"),
            date_display=fm.published_at.strftime("%b %d, %Y"),
            rfc822_date=format_datetime(fm.published_at),
            excerpt=fm.excerpt,
            featured_image=fm.featured_image,
            categories=fm.categories,
            tags=fm.tags,
            reading_minutes=reading_minutes,
            body_html=doc.body_html,
        )

    def _copy_static_assets(self, dist: Path) -> bool:
        assets_root = self._config.paths.assets_dir
        dim_assets = assets_root / "dimension" / "assets"
        if dim_assets.exists():
            shutil.copytree(dim_assets, dist / "assets", dirs_exist_ok=True)
        dim_images = assets_root / "dimension" / "images"
        if dim_images.exists():
            shutil.copytree(dim_images, dist / "images", dirs_exist_ok=True)

        custom_assets = assets_root / "custom"
        if custom_assets.exists():
            shutil.copytree(custom_assets, dist / "assets", dirs_exist_ok=True)

        media_dir = assets_root / "media"
        if media_dir.exists():
            shutil.copytree(media_dir, dist / "assets" / "media", dirs_exist_ok=True)

        cv_pdf = self._find_cv_pdf()
        if cv_pdf is not None:
            (dist / "assets").mkdir(parents=True, exist_ok=True)
            shutil.copy2(cv_pdf, dist / "assets" / "cv.pdf")
            return True
        return False

    def _find_cv_pdf(self) -> Path | None:
        raw_media = self._config.paths.raw_media_dir
        if not raw_media.exists():
            return None
        matches = sorted(raw_media.glob("CV-*.pdf"))
        return matches[0] if matches else None

    def _render_file(
        self,
        env: Environment,
        template_name: str,
        output_path: Path,
        **context: object,
    ) -> None:
        rendered = env.get_template(template_name).render(**context)
        output_path.write_text(rendered, encoding="utf-8")
