"""Domain enums for content, media resolution, and project metadata."""

from enum import StrEnum


class ContentKind(StrEnum):
    """WordPress / static site content item kind."""

    POST = "post"
    PAGE = "page"
    ATTACHMENT = "attachment"


class PostStatus(StrEnum):
    """Publication status from WordPress WXR."""

    PUBLISH = "publish"
    DRAFT = "draft"
    PRIVATE = "private"
    INHERIT = "inherit"
    TRASH = "trash"
    OTHER = "other"


class MediaKind(StrEnum):
    """Supported local media asset types."""

    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    OTHER = "other"


class MediaResolutionStatus(StrEnum):
    """Outcome of resolving a referenced media URL."""

    RESOLVED_LOCAL = "resolved_local"
    MIRRORED_EXTERNAL = "mirrored_external"
    EXTERNAL_LIVE = "external_live"
    BROKEN_LOCAL = "broken_local"
    BROKEN_EXTERNAL = "broken_external"
    SKIPPED = "skipped"


class ProjectStatus(StrEnum):
    """Lifecycle status of a featured personal project."""

    ACTIVE = "active"
    MAINTAINED = "maintained"
    ARCHIVE = "archive"


class Continent(StrEnum):
    """Geographic continent grouping for the blog archive."""

    EUROPE = "Europe"
    ASIA = "Asia"
    NORTH_AMERICA = "North America"
    OTHER = "General & Dispatches"
