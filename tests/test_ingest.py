"""Unit tests for WordPress WXR parsing, content cleaning, and frontmatter storage."""

from datetime import UTC, datetime
from pathlib import Path

from sitebuilder.domain import ContentDocument, ContentFrontmatter, ContentKind, PostStatus
from sitebuilder.ingest import ContentCleaner, ContentStore, WxrParser

_SAMPLE_WXR = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"
  xmlns:excerpt="http://wordpress.org/export/1.2/excerpt/"
  xmlns:content="http://purl.org/rss/1.0/modules/content/"
  xmlns:dc="http://purl.org/dc/elements/1.1/"
  xmlns:wp="http://wordpress.org/export/1.2/">
  <channel>
    <title>Travel Acorn</title>
    <link>https://travelacorn.cz</link>
    <item>
      <title>Prague Hero</title>
      <wp:post_id>99</wp:post_id>
      <wp:post_type>attachment</wp:post_type>
      <wp:status>inherit</wp:status>
      <wp:attachment_url>https://travelacorn.cz/wp-content/uploads/2017/05/prague.jpg</wp:attachment_url>
    </item>
    <item>
      <title>Hello Prague</title>
      <link>https://travelacorn.cz/hello-prague/</link>
      <dc:creator>acorn</dc:creator>
      <wp:post_id>101</wp:post_id>
      <wp:post_name>hello-prague</wp:post_name>
      <wp:post_date_gmt>2017-05-12 10:30:00</wp:post_date_gmt>
      <wp:post_type>post</wp:post_type>
      <wp:status>publish</wp:status>
      <category domain="category">travel</category>
      <category domain="post_tag">czechia</category>
      <content:encoded><![CDATA[[caption width="800"]
<img src="https://travelacorn.cz/wp-content/uploads/prague.jpg" width="800" height="600" />
Charles Bridge[/caption]

[embed]https://youtu.be/qu-YH-zUuB0[/embed]]]></content:encoded>
      <excerpt:encoded><![CDATA[]]></excerpt:encoded>
      <wp:postmeta>
        <wp:meta_key>_thumbnail_id</wp:meta_key>
        <wp:meta_value>99</wp:meta_value>
      </wp:postmeta>
    </item>
    <item>
      <title>Draft Post</title>
      <wp:post_id>102</wp:post_id>
      <wp:post_name>draft-post</wp:post_name>
      <wp:post_date_gmt>2017-05-13 10:00:00</wp:post_date_gmt>
      <wp:post_type>post</wp:post_type>
      <wp:status>draft</wp:status>
      <content:encoded><![CDATA[Secret]]></content:encoded>
    </item>
  </channel>
</rss>
"""


def test_wxr_parser_extracts_published_posts_and_attachments(tmp_path: Path) -> None:
    wxr_file = tmp_path / "export.xml"
    wxr_file.write_text(_SAMPLE_WXR, encoding="utf-8")

    export = WxrParser().parse(wxr_file)

    assert export.site_title == "Travel Acorn"
    assert len(export.attachments) == 1
    assert export.attachments[0].post_id == 99
    assert len(export.posts) == 1
    post = export.posts[0]
    assert post.slug == "hello-prague"
    assert post.status == PostStatus.PUBLISH
    assert post.categories == ["travel"]
    assert post.tags == ["czechia"]
    assert post.featured_attachment_id == 99


def test_content_cleaner_transforms_shortcodes_and_extracts_media() -> None:
    cleaner = ContentCleaner()
    raw = (
        '[caption width="800"]<img src="https://travelacorn.cz/a.jpg" width="800" height="600" /> '
        "Sunset view[/caption]\n\n"
        "[embed]https://youtu.be/qu-YH-zUuB0[/embed]\n\n"
        '[video mp4="https://travelacorn.cz/clip.mp4"][/video]\n\n'
        "Plain paragraph."
    )
    cleaned = cleaner.clean_html(raw)

    assert '<figure class="post-figure">' in cleaned
    assert "<figcaption>Sunset view</figcaption>" in cleaned
    assert 'loading="lazy"' in cleaned
    assert "youtube-nocookie.com/embed/qu-YH-zUuB0" in cleaned
    assert "<video controls" in cleaned
    assert "<p>Plain paragraph.</p>" in cleaned

    urls = cleaner.extract_media_urls(cleaned)
    assert urls == ["https://travelacorn.cz/a.jpg", "https://travelacorn.cz/clip.mp4"]
    assert "Sunset view" in cleaner.build_excerpt(cleaned)


def test_content_store_roundtrip(tmp_path: Path) -> None:
    store = ContentStore(tmp_path)
    doc = ContentDocument(
        frontmatter=ContentFrontmatter(
            title="Hello Prague",
            slug="hello-prague",
            kind=ContentKind.POST,
            published_at=datetime(2017, 5, 12, 10, 30, tzinfo=UTC),
            author="acorn",
            categories=["travel"],
            tags=["czechia"],
            excerpt="A walk across Charles Bridge.",
            featured_image="/assets/media/2017/hello-prague/prague.webp",
        ),
        body_html="<p>Hello world.</p>",
    )

    written = store.write_document(doc)
    assert written == tmp_path / "posts" / "2017-05-12-hello-prague.md"

    loaded = store.load_all(ContentKind.POST)
    assert len(loaded) == 1
    assert loaded[0].frontmatter == doc.frontmatter
    assert loaded[0].body_html == "<p>Hello world.</p>"
