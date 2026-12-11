"""Centralized pydantic-settings configuration for the site builder."""

from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SiteIdentityConfig(BaseModel):
    """Public site branding and URL settings."""

    title: str = "Brandon Eychaner"
    blog_title: str = "Travel Acorn"
    tagline: str = (
        "AI engineering, computational linguistics, travel writing, photography, and music."
    )
    base_url: str = "https://hbeychaner.github.io"
    media_base_url: str = "https://pub-ad06c6769dff40ff8b0d37dc80778260.r2.dev"
    legacy_domain: str = "travelacorn.cz"
    author_name: str = "Brandon Eychaner"
    github_url: str = "https://github.com/hbeychaner"
    linkedin_url: str = "https://www.linkedin.com/in/haroldeychaner"
    youtube_music_url: str = "https://music.youtube.com/@travelacorn"


class PathsConfig(BaseModel):
    """Filesystem paths for raw inputs, authored content, assets, and build output."""

    raw_wxr_path: Path = Path("data/raw/Website/WordPress.2024-12-03.xml")
    raw_blogger_feed_path: Path | None = Path("data/raw/Takeout/Blogger/Blogs/Locatum/feed.atom")
    raw_media_dir: Path = Path("data/raw/media_library_export-2024_12_03_21_59_39")
    extra_media_dirs: list[Path] = Field(
        default_factory=lambda: [Path("data/raw/Takeout/Blogger/Albums")]
    )
    content_dir: Path = Path("content")
    assets_dir: Path = Path("assets")
    templates_dir: Path = Path("templates")
    dist_dir: Path = Path("dist")


class MediaConfig(BaseModel):
    """Image optimization and GitHub Pages size-guard settings."""

    max_image_width_px: int = Field(default=1600, ge=320)
    webp_quality: int = Field(default=82, ge=1, le=100)
    max_file_size_mb: int = Field(default=50, ge=1, le=100)


class CvConfig(BaseModel):
    """LaTeX CV compilation settings."""

    cv_dir: Path = Path("cv")
    root_tex: str = "resume.tex"
    output_pdf: Path = Path("assets/custom/cv.pdf")


class SiteBuilderConfig(BaseSettings):
    """Root configuration loaded from environment variables with SITEBUILDER_ prefix."""

    model_config = SettingsConfigDict(
        env_prefix="SITEBUILDER_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    site: SiteIdentityConfig = Field(default_factory=SiteIdentityConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    media: MediaConfig = Field(default_factory=MediaConfig)
    cv: CvConfig = Field(default_factory=CvConfig)


@lru_cache(maxsize=1)
def get_config() -> SiteBuilderConfig:
    """Return the cached root configuration instance."""
    return SiteBuilderConfig()
