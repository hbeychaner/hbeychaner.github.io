"""Unit tests for media deduplication, stem resolution, WebP optimization, and migration."""

from pathlib import Path

from PIL import Image

from sitebuilder.config import MediaConfig, PathsConfig, SiteBuilderConfig
from sitebuilder.container import Container
from sitebuilder.domain import ContentKind
from sitebuilder.media import ImageOptimizer, MediaCatalog, normalize_media_stem

_MINI_WXR = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"
  xmlns:excerpt="http://wordpress.org/export/1.2/excerpt/"
  xmlns:content="http://purl.org/rss/1.0/modules/content/"
  xmlns:dc="http://purl.org/dc/elements/1.1/"
  xmlns:wp="http://wordpress.org/export/1.2/">
  <channel>
    <title>Travel Acorn</title>
    <link>https://travelacorn.cz</link>
    <item>
      <title>Prague Trip</title>
      <link>https://travelacorn.cz/prague-trip/</link>
      <dc:creator>acorn</dc:creator>
      <wp:post_id>1</wp:post_id>
      <wp:post_name>prague-trip</wp:post_name>
      <wp:post_date_gmt>2017-07-01 12:00:00</wp:post_date_gmt>
      <wp:post_type>post</wp:post_type>
      <wp:status>publish</wp:status>
      <category domain="category">travel</category>
      <content:encoded><![CDATA[<p>Look:</p>
<img src="https://travelacorn.cz/wp-content/uploads/2017/07/IMG_001-1024x768.jpg" />
<img src="https://travelacorn.cz/wp-content/uploads/2017/07/missing.jpg" />]]></content:encoded>
    </item>
  </channel>
</rss>
"""


def _write_test_jpeg(path: Path, size: tuple[int, int] = (2000, 1000)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", size, color=(40, 120, 200))
    img.save(path, format="JPEG")


def test_normalize_media_stem_strips_wordpress_suffixes() -> None:
    assert normalize_media_stem("IMG_2243-1-scaled.jpg") == "img_2243"
    assert normalize_media_stem("crop-0-0-2560-1332-0-IMG_2243-3-scaled.jpg") == "img_2243"
    assert normalize_media_stem("photo-1024x768.png") == "photo"
    assert normalize_media_stem("photo-e1501234567890.jpg") == "photo"
    assert normalize_media_stem("blogger-image-123(2).jpg") == "blogger-image-123"


def test_media_catalog_deduplicates_and_resolves(tmp_path: Path) -> None:
    media_dir = tmp_path / "raw_media"
    _write_test_jpeg(media_dir / "IMG_001-scaled.jpg", (800, 600))
    (media_dir / "IMG_001-1-scaled.jpg").write_bytes(
        (media_dir / "IMG_001-scaled.jpg").read_bytes()
    )

    catalog = MediaCatalog.from_directory(media_dir)
    assert catalog.raw_file_count == 2
    assert catalog.unique_file_count == 1

    resolved = catalog.resolve_url(
        "https://travelacorn.cz/wp-content/uploads/2017/07/IMG_001-1024x768.jpg"
    )
    assert resolved is not None
    assert resolved.original_filename == "IMG_001-scaled.jpg"


def test_image_optimizer_resizes_to_webp(tmp_path: Path) -> None:
    media_dir = tmp_path / "raw_media"
    _write_test_jpeg(media_dir / "wide.jpg", (2400, 1200))
    catalog = MediaCatalog.from_directory(media_dir)
    asset = catalog.resolve_url("wide.jpg")
    assert asset is not None

    optimizer = ImageOptimizer(MediaConfig(max_image_width_px=1200, webp_quality=80))
    out_path = optimizer.export_asset(asset, tmp_path / "out")
    assert out_path is not None
    assert out_path.suffix == ".webp"

    with Image.open(out_path) as result:
        assert result.width == 1200
        assert result.height == 600


def test_migration_service_rewrites_local_and_reports_broken(tmp_path: Path) -> None:
    wxr_path = tmp_path / "export.xml"
    wxr_path.write_text(_MINI_WXR, encoding="utf-8")
    raw_media = tmp_path / "raw_media"
    _write_test_jpeg(raw_media / "IMG_001-scaled.jpg", (1800, 900))

    config = SiteBuilderConfig(
        paths=PathsConfig(
            raw_wxr_path=wxr_path,
            raw_blogger_feed_path=None,
            raw_media_dir=raw_media,
            extra_media_dirs=[],
            content_dir=tmp_path / "content",
            assets_dir=tmp_path / "assets",
            templates_dir=tmp_path / "templates",
            dist_dir=tmp_path / "dist",
        )
    )
    container = Container(config)
    report = container.migration_service.run(mirror_external=False)

    assert report.resolved_local_count == 1
    assert report.broken_local_count == 1
    posts = container.store.load_all(ContentKind.POST)
    assert len(posts) == 1
    assert "/assets/media/2017/prague-trip/img_001.webp" in posts[0].body_html
    assert posts[0].frontmatter.featured_image == "/assets/media/2017/prague-trip/img_001.webp"
