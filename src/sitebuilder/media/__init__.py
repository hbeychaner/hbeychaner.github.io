"""Media deduplication, optimization, and migration exports."""

from sitebuilder.media.catalog import MediaCatalog, classify_media_kind, normalize_media_stem
from sitebuilder.media.migration import MigrationService
from sitebuilder.media.optimizer import ImageOptimizer

__all__ = [
    "ImageOptimizer",
    "MediaCatalog",
    "MigrationService",
    "classify_media_kind",
    "normalize_media_stem",
]
