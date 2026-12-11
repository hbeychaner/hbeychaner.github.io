"""Media deduplication, optimization, and migration exports."""

from sitebuilder.media.catalog import MediaCatalog, classify_media_kind, normalize_media_stem
from sitebuilder.media.migration import MigrationService
from sitebuilder.media.optimizer import ImageOptimizer
from sitebuilder.media.photo_sync import PhotographySyncService, PhotoSyncResult
from sitebuilder.media.r2_sync import R2Credentials, R2MediaSyncer, SyncSummary

__all__ = [
    "ImageOptimizer",
    "MediaCatalog",
    "MigrationService",
    "PhotoSyncResult",
    "PhotographySyncService",
    "R2Credentials",
    "R2MediaSyncer",
    "SyncSummary",
    "classify_media_kind",
    "normalize_media_stem",
]
