"""Unit tests for the Dimension Jinja2 static site renderer and project loader."""

from datetime import UTC, datetime
from pathlib import Path

from sitebuilder.config import PathsConfig, SiteBuilderConfig
from sitebuilder.container import Container
from sitebuilder.domain import ContentDocument, ContentFrontmatter, ContentKind

_REPO_TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


def test_site_renderer_builds_hub_archive_and_posts(tmp_path: Path) -> None:
    content_dir = tmp_path / "content"
    content_dir.mkdir(parents=True)
    (content_dir / "projects.yaml").write_text(
        """projects:
  - slug: ubi
    name: Ubi
    tagline: Language platform
    description: Rigorous language learning platform.
    status: active
    tech_stack: [Python, Angular]
""",
        encoding="utf-8",
    )

    config = SiteBuilderConfig(
        paths=PathsConfig(
            raw_wxr_path=tmp_path / "missing.xml",
            raw_media_dir=tmp_path / "missing_media",
            content_dir=content_dir,
            assets_dir=tmp_path / "assets",
            templates_dir=_REPO_TEMPLATES,
            dist_dir=tmp_path / "dist",
        )
    )
    container = Container(config)
    container.store.write_document(
        ContentDocument(
            frontmatter=ContentFrontmatter(
                title="Osaka Ramen",
                slug="osaka-ramen",
                kind=ContentKind.POST,
                published_at=datetime(2017, 7, 1, 9, 0, tzinfo=UTC),
                author="Brandon Eychaner",
                categories=["travel"],
                tags=["japan", "osaka"],
                excerpt="Late-night ramen in Osaka.",
                featured_image="/assets/media/2017/osaka-ramen/bowl.webp",
            ),
            body_html=(
                "Best **ramen** in Osaka.\n\n![Ramen](/assets/media/2017/osaka-ramen/bowl.webp)"
            ),
        )
    )

    summary = container.renderer.build()
    assert summary.post_count == 1
    assert summary.mapped_post_count == 1
    assert summary.project_count == 1

    index_html = (tmp_path / "dist" / "index.html").read_text(encoding="utf-8")
    assert "Brandon Eychaner" in index_html
    assert 'href="/projects/"' in index_html
    assert 'href="/music/"' in index_html
    assert 'href="/photography/"' in index_html
    assert 'href="/cv/"' in index_html
    assert 'href="/about/"' in index_html
    assert "feed.xml" not in index_html

    projects_html = (tmp_path / "dist" / "projects" / "index.html").read_text(encoding="utf-8")
    assert "Ubi" in projects_html
    assert "polyglot" not in projects_html.lower()

    music_html = (tmp_path / "dist" / "music" / "index.html").read_text(encoding="utf-8")
    assert "music.youtube.com/@travelacorn" in music_html

    assert (tmp_path / "dist" / "photography" / "index.html").exists()

    about_html = (tmp_path / "dist" / "about" / "index.html").read_text(encoding="utf-8")
    assert "linkedin.com/in/haroldeychaner" in about_html
    assert "music.youtube.com/@travelacorn" in about_html

    assert (tmp_path / "dist" / "cv" / "index.html").exists()

    blog_html = (tmp_path / "dist" / "blog" / "index.html").read_text(encoding="utf-8")
    assert "data-continent-group" in blog_html
    assert "data-country-chip" in blog_html
    assert "data-year-chip" in blog_html
    assert "Asia" in blog_html
    assert "Japan" in blog_html

    post_html = (tmp_path / "dist" / "blog" / "2017" / "osaka-ramen" / "index.html").read_text(
        encoding="utf-8"
    )
    assert "<strong>ramen</strong>" in post_html
    assert "Osaka, Japan" in post_html
    assert 'class="post-hero"' not in post_html
    assert (tmp_path / "dist" / "blog" / "search-index.json").exists()
    assert (tmp_path / "dist" / "blog" / "map-data.json").exists()
    assert not (tmp_path / "dist" / "feed.xml").exists()
    assert (tmp_path / "dist" / "sitemap.xml").exists()
    assert (tmp_path / "dist" / "404.html").exists()

    robots = (tmp_path / "dist" / "robots.txt").read_text(encoding="utf-8")
    assert "User-agent: GPTBot" in robots
    assert "Disallow: /assets/cv.pdf" in robots
