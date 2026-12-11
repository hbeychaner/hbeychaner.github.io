"""Unit tests for centralized sitebuilder configuration."""

from pathlib import Path

from sitebuilder.config import SiteBuilderConfig, get_config


def test_default_config_values() -> None:
    config = SiteBuilderConfig()
    assert config.site.title == "Brandon Eychaner"
    assert config.site.blog_title == "Travel Acorn"
    assert config.site.base_url == "https://hbeychaner.github.io"
    assert config.site.linkedin_url == "https://www.linkedin.com/in/haroldeychaner"
    assert config.paths.raw_wxr_path == Path("data/raw/Website/WordPress.2024-12-03.xml")
    assert config.media.max_image_width_px == 1600
    assert config.media.webp_quality == 82


def test_get_config_returns_singleton() -> None:
    first = get_config()
    second = get_config()
    assert first is second
