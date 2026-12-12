"""Jinja2 static site renderer for the HTML5 UP Dimension hub and Travel Acorn blog."""

import json
import math
import re
import shutil
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import markdown
from bs4 import BeautifulSoup
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pydantic import BaseModel

from sitebuilder.config import SiteBuilderConfig
from sitebuilder.domain import ContentDocument, ContentKind, Continent, GeoLocation, PhotoAlbum
from sitebuilder.geo import LocationResolver
from sitebuilder.ingest import ContentStore
from sitebuilder.render.project_loader import MusicLoader, PhotographyLoader, ProjectLoader

_WORDS_PER_MINUTE = 220
_HTML_BLOCK_START_RE = re.compile(
    r"^\s*<(?:p|div|figure|blockquote|ul|ol|h[1-6]|table|hr|pre|iframe|video|section|article)\b",
    re.IGNORECASE,
)


class PostView(BaseModel):
    """Template view model for a rendered blog post."""

    title: str
    slug: str
    url: str
    year: str
    iso_date: str
    date_display: str
    excerpt: str
    featured_image: str | None
    show_hero_image: bool = False
    location_label: str | None = None
    location_country: str | None = None
    location: GeoLocation | None = None
    categories: list[str]
    tags: list[str]
    reading_minutes: int
    body_html: str


class MapPostItem(BaseModel):
    """Compact post entry attached to a map pin."""

    title: str
    url: str
    date: str
    excerpt: str
    thumb: str | None = None


class MapPin(BaseModel):
    """Aggregated map pin for a city or country."""

    label: str
    country: str
    lat: float
    lng: float
    posts: list[MapPostItem]


class CountryGroup(BaseModel):
    """Posts grouped under a single country expander."""

    name: str
    posts: list[PostView]


class ContinentGroup(BaseModel):
    """Countries grouped under a top-level continent expander."""

    name: str
    post_count: int
    countries: list[CountryGroup]


class YearGroup(BaseModel):
    """Posts grouped under a single year expander."""

    year: str
    posts: list[PostView]


class BuildSummary(BaseModel):
    """Summary metrics produced by SiteRenderer.build()."""

    post_count: int
    mapped_post_count: int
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
        music_loader: MusicLoader,
        photography_loader: PhotographyLoader,
        location_resolver: LocationResolver,
    ) -> None:
        self._config = config
        self._store = store
        self._project_loader = project_loader
        self._music_loader = music_loader
        self._photography_loader = photography_loader
        self._location_resolver = location_resolver

    def build(self) -> BuildSummary:
        """Render the complete static site into config.paths.dist_dir."""
        dist = self._config.paths.dist_dir
        dist.mkdir(parents=True, exist_ok=True)
        # Clear children in-place so an active local preview server keeps the same directory inode.
        for child in dist.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()

        env = Environment(
            loader=FileSystemLoader(str(self._config.paths.templates_dir)),
            autoescape=select_autoescape(enabled_extensions=("html", "xml")),
        )

        raw_posts = self._store.load_all(ContentKind.POST)
        raw_pages = self._store.load_all(ContentKind.PAGE)
        projects = self._project_loader.load(self._config.paths.content_dir / "projects.yaml")
        music = self._music_loader.load(self._config.paths.content_dir / "music.yaml")
        photography = self._photography_loader.load(
            self._config.paths.content_dir / "photography.yaml"
        )
        rewritten_albums = [self._rewrite_album_urls(album) for album in photography.albums]

        post_views = [self._to_post_view(doc) for doc in raw_posts]
        map_pins = self._build_map_pins(post_views)
        continent_groups = self._build_continent_groups(post_views)
        year_groups = self._build_year_groups(post_views)
        mapped_count = sum(1 for p in post_views if p.location is not None)
        countries = sorted({p.location_country for p in post_views if p.location_country})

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
            total_posts=len(post_views),
            total_countries=len(countries),
            current_year=current_year,
        )

        projects_dir = dist / "projects"
        projects_dir.mkdir(parents=True, exist_ok=True)
        self._render_file(
            env,
            "projects.html",
            projects_dir / "index.html",
            site=self._config.site,
            projects=projects.projects,
            current_year=current_year,
        )

        music_dir = dist / "music"
        music_dir.mkdir(parents=True, exist_ok=True)
        self._render_file(
            env,
            "music.html",
            music_dir / "index.html",
            site=self._config.site,
            music=music,
            current_year=current_year,
        )

        photo_dir = dist / "photography"
        photo_dir.mkdir(parents=True, exist_ok=True)
        self._render_file(
            env,
            "photography.html",
            photo_dir / "index.html",
            site=self._config.site,
            intro=photography.intro,
            albums=rewritten_albums,
            total_photos=sum(len(a.photos) for a in rewritten_albums),
            current_year=current_year,
        )

        cv_dir = dist / "cv"
        cv_dir.mkdir(parents=True, exist_ok=True)
        self._render_file(
            env,
            "cv.html",
            cv_dir / "index.html",
            site=self._config.site,
            cv_page=cv_page,
            has_cv_pdf=has_cv_pdf,
            current_year=current_year,
        )

        about_dir = dist / "about"
        about_dir.mkdir(parents=True, exist_ok=True)
        self._render_file(
            env,
            "about.html",
            about_dir / "index.html",
            site=self._config.site,
            total_posts=len(post_views),
            total_countries=len(countries),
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
            continent_groups=continent_groups,
            year_groups=year_groups,
            total_posts=len(post_views),
            mapped_posts=mapped_count,
            total_locations=len(map_pins),
            total_countries=len(countries),
            countries=countries,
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
                "location": p.location_label,
                "tags": p.tags,
                "excerpt": p.excerpt,
            }
            for p in post_views
        ]
        (blog_dir / "search-index.json").write_text(
            json.dumps(search_index, ensure_ascii=False),
            encoding="utf-8",
        )
        (blog_dir / "map-data.json").write_text(
            json.dumps([pin.model_dump(mode="json") for pin in map_pins], ensure_ascii=False),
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
            "sitemap.xml",
            dist / "sitemap.xml",
            site=self._config.site,
            posts=post_views,
        )
        self._render_file(
            env,
            "robots.txt",
            dist / "robots.txt",
            site=self._config.site,
        )

        return BuildSummary(
            post_count=len(post_views),
            mapped_post_count=mapped_count,
            page_count=len(raw_pages),
            project_count=len(projects.projects),
            dist_dir=dist,
        )

    def _to_post_view(self, doc: ContentDocument) -> PostView:
        fm = doc.frontmatter
        year = fm.published_at.strftime("%Y")
        rendered_body = self._render_body_html(doc.body_html)
        plain = BeautifulSoup(rendered_body, "lxml").get_text(" ", strip=True)
        words = len(plain.split())
        reading_minutes = max(1, math.ceil(words / _WORDS_PER_MINUTE))
        geo = fm.location or self._location_resolver.resolve(fm.tags, fm.title, fm.slug)
        featured = self._rewrite_media_url(fm.featured_image)
        body_html = self._rewrite_media_html(rendered_body)
        show_hero = bool(featured and featured not in body_html)
        return PostView(
            title=fm.title,
            slug=fm.slug,
            url=f"/blog/{year}/{fm.slug}/",
            year=year,
            iso_date=fm.published_at.strftime("%Y-%m-%d"),
            date_display=fm.published_at.strftime("%b %d, %Y"),
            excerpt=fm.excerpt,
            featured_image=featured,
            show_hero_image=show_hero,
            location_label=geo.label if geo else None,
            location_country=geo.country if geo else None,
            location=geo,
            categories=fm.categories,
            tags=fm.tags,
            reading_minutes=reading_minutes,
            body_html=body_html,
        )

    def _render_body_html(self, raw_body: str) -> str:
        stripped = raw_body.strip()
        if not stripped or _HTML_BLOCK_START_RE.match(stripped):
            return stripped
        return markdown.markdown(stripped, extensions=["extra", "smarty"])

    def _rewrite_album_urls(self, album: PhotoAlbum) -> PhotoAlbum:
        updated = [
            photo.model_copy(
                update={"image_url": self._rewrite_media_url(photo.image_url) or photo.image_url}
            )
            for photo in album.photos
        ]
        return album.model_copy(update={"photos": updated})

    def _rewrite_media_url(self, url: str | None) -> str | None:
        if url is None:
            return None
        base = self._config.site.media_base_url.rstrip("/")
        if base and url.startswith("/assets/media/"):
            return f"{base}/{url.removeprefix('/assets/media/')}"
        return url

    def _rewrite_media_html(self, html_content: str) -> str:
        base = self._config.site.media_base_url.rstrip("/")
        if not base:
            return html_content
        return html_content.replace("/assets/media/", f"{base}/")

    def _build_map_pins(self, posts: list[PostView]) -> list[MapPin]:
        grouped: dict[str, MapPin] = {}
        for post in posts:
            if post.location is None:
                continue
            key = post.location.label
            item = MapPostItem(
                title=post.title,
                url=post.url,
                date=post.date_display,
                excerpt=post.excerpt,
                thumb=post.featured_image,
            )
            pin = grouped.get(key)
            if pin is None:
                grouped[key] = MapPin(
                    label=post.location.label,
                    country=post.location.country,
                    lat=post.location.latitude,
                    lng=post.location.longitude,
                    posts=[item],
                )
            else:
                pin.posts.append(item)
        return sorted(grouped.values(), key=lambda p: len(p.posts), reverse=True)

    def _build_continent_groups(self, posts: list[PostView]) -> list[ContinentGroup]:
        order = (Continent.EUROPE, Continent.ASIA, Continent.NORTH_AMERICA, Continent.OTHER)
        by_continent: dict[Continent, dict[str, list[PostView]]] = {c: {} for c in order}
        for post in posts:
            continent = post.location.continent if post.location else Continent.OTHER
            country = post.location.country if post.location else "General"
            by_continent[continent].setdefault(country, []).append(post)

        groups: list[ContinentGroup] = []
        for continent in order:
            country_map = by_continent[continent]
            if not country_map:
                continue
            countries = [
                CountryGroup(name=name, posts=c_posts)
                for name, c_posts in sorted(
                    country_map.items(),
                    key=lambda kv: (-len(kv[1]), kv[0]),
                )
            ]
            total = sum(len(c.posts) for c in countries)
            groups.append(
                ContinentGroup(name=continent.value, post_count=total, countries=countries)
            )
        return groups

    def _build_year_groups(self, posts: list[PostView]) -> list[YearGroup]:
        by_year: dict[str, list[PostView]] = {}
        for post in posts:
            by_year.setdefault(post.year, []).append(post)
        return [
            YearGroup(year=year, posts=y_posts)
            for year, y_posts in sorted(by_year.items(), key=lambda kv: kv[0], reverse=True)
        ]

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
        if not self._config.site.media_base_url.strip() and media_dir.exists():
            shutil.copytree(media_dir, dist / "assets" / "media", dirs_exist_ok=True)

        if (dist / "assets" / "cv.pdf").exists():
            return True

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
