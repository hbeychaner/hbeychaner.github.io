"""Pydantic v2 domain models for WXR parsing, authored content, media, and projects."""

from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

from sitebuilder.domain.enums import (
    ContentKind,
    Continent,
    MediaKind,
    MediaResolutionStatus,
    PostStatus,
    ProjectStatus,
)


class WxrAttachment(BaseModel):
    """Attachment item extracted from a WordPress WXR export."""

    post_id: int
    title: str
    url: str
    filename: str
    post_parent: int = 0


class WxrDocument(BaseModel):
    """Raw post or page item extracted from a WordPress WXR export."""

    post_id: int
    kind: ContentKind
    status: PostStatus
    title: str
    slug: str
    published_at: datetime
    author: str
    categories: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    body_html: str
    excerpt: str = ""
    legacy_link: str = ""
    featured_attachment_id: int | None = None


class WxrExport(BaseModel):
    """Complete parsed WordPress WXR export."""

    site_title: str
    site_link: str
    posts: list[WxrDocument] = Field(default_factory=list[WxrDocument])
    pages: list[WxrDocument] = Field(default_factory=list[WxrDocument])
    attachments: list[WxrAttachment] = Field(default_factory=list[WxrAttachment])


class GeoLocation(BaseModel):
    """Geographic coordinates and display label for a blog post."""

    label: str
    country: str
    continent: Continent = Continent.OTHER
    latitude: float
    longitude: float


class ContentFrontmatter(BaseModel):
    """YAML frontmatter stored at the top of migrated content files."""

    title: str
    slug: str
    kind: ContentKind
    published_at: datetime
    author: str
    categories: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    excerpt: str = ""
    featured_image: str | None = None
    location: GeoLocation | None = None
    legacy_url: str = ""
    draft: bool = False


class ContentDocument(BaseModel):
    """Normalized post or page ready for storage and rendering."""

    frontmatter: ContentFrontmatter
    body_html: str
    source_path: Path | None = None


class MediaAsset(BaseModel):
    """Deduplicated local media file in the raw export catalog."""

    sha256: str
    canonical_path: Path
    original_filename: str
    normalized_stem: str
    extension: str
    size_bytes: int
    kind: MediaKind
    duplicate_filenames: list[str] = Field(default_factory=list)


class MediaResolution(BaseModel):
    """Resolution result for a single URL referenced by a post or page."""

    source_slug: str
    original_url: str
    status: MediaResolutionStatus
    resolved_web_path: str | None = None
    matched_local_path: Path | None = None
    note: str = ""


class MediaAuditReport(BaseModel):
    """Aggregated summary of media deduplication, optimization, and broken links."""

    raw_file_count: int
    unique_file_count: int
    raw_total_bytes: int
    unique_total_bytes: int
    optimized_total_bytes: int = 0
    resolved_local_count: int = 0
    mirrored_external_count: int = 0
    broken_local_count: int = 0
    broken_external_count: int = 0
    broken_items: list[MediaResolution] = Field(default_factory=list[MediaResolution])


class ProjectEntry(BaseModel):
    """Personal project card displayed on the Dimension Projects panel."""

    slug: str
    name: str
    tagline: str
    description: str
    status: ProjectStatus = ProjectStatus.ACTIVE
    repo_url: str | None = None
    live_url: str | None = None
    tech_stack: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)


class ProjectCatalog(BaseModel):
    """Root container for content/projects.yaml."""

    projects: list[ProjectEntry] = Field(default_factory=list[ProjectEntry])


class MusicTrack(BaseModel):
    """Single music track or release displayed on /music/."""

    title: str
    year: str = ""
    description: str = ""
    youtube_music_url: str
    youtube_embed_id: str | None = None
    tags: list[str] = Field(default_factory=list[str])


class MusicCatalog(BaseModel):
    """Root container for content/music.yaml."""

    bio: str = ""
    channel_url: str = "https://music.youtube.com/@travelacorn"
    tracks: list[MusicTrack] = Field(default_factory=list[MusicTrack])


class PhotoItem(BaseModel):
    """Single curated photograph in a portfolio album."""

    title: str
    image_url: str
    location: str = ""
    caption: str = ""
    year: str = ""


class PhotoAlbum(BaseModel):
    """Named photography series or gallery section."""

    slug: str
    title: str
    description: str = ""
    photos: list[PhotoItem] = Field(default_factory=list[PhotoItem])


class PhotographyCatalog(BaseModel):
    """Root container for content/photography.yaml."""

    intro: str = ""
    albums: list[PhotoAlbum] = Field(default_factory=list[PhotoAlbum])
