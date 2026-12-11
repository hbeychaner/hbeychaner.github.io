"""Automated photography portfolio optimizer, YAML updater, and R2 syncer."""

import re
from pathlib import Path

import yaml
from pydantic import BaseModel

from sitebuilder.config import MediaConfig
from sitebuilder.domain import MediaAsset, MediaKind, PhotoAlbum, PhotoItem
from sitebuilder.media.optimizer import ImageOptimizer
from sitebuilder.media.r2_sync import R2Credentials, R2MediaSyncer
from sitebuilder.render.project_loader import PhotographyLoader

_PHOTO_EXTS = frozenset({".jpg", ".jpeg", ".png", ".webp"})
_SLUG_RE = re.compile(r"[^a-z0-9]+")


class PhotoSyncResult(BaseModel):
    """Summary of a photography ingestion and sync run."""

    albums_count: int
    total_photos: int
    newly_added: int
    r2_uploaded: int


class PhotographySyncService:
    """Optimizes raw photos in data/photos/<album>/, updates photography.yaml, and syncs to R2."""

    def __init__(
        self,
        raw_photos_dir: Path,
        assets_dir: Path,
        photography_yaml_path: Path,
        loader: PhotographyLoader,
        r2_syncer: R2MediaSyncer,
    ) -> None:
        self._raw_photos_dir = raw_photos_dir
        self._assets_dir = assets_dir
        self._yaml_path = photography_yaml_path
        self._loader = loader
        self._r2_syncer = r2_syncer
        # Portfolio photos use higher resolution & quality than standard blog snapshots.
        self._optimizer = ImageOptimizer(MediaConfig(max_image_width_px=2400, webp_quality=86))

    def sync(self, *, upload_to_r2: bool = True) -> PhotoSyncResult:
        """Process raw album folders into WebP, update content/photography.yaml, and sync to R2."""
        catalog = self._loader.load(self._yaml_path)
        album_by_slug = {album.slug: album for album in catalog.albums}
        newly_added = 0

        if self._raw_photos_dir.exists():
            for album_dir in sorted(p for p in self._raw_photos_dir.iterdir() if p.is_dir()):
                slug = _SLUG_RE.sub("-", album_dir.name.lower()).strip("-") or "gallery"
                album = album_by_slug.get(slug)
                if album is None:
                    album = PhotoAlbum(slug=slug, title=album_dir.name)
                    catalog.albums.append(album)
                    album_by_slug[slug] = album

                existing_urls = {p.image_url for p in album.photos}
                target_dir = self._assets_dir / "media" / "photography" / slug
                for img_path in sorted(album_dir.iterdir()):
                    if not img_path.is_file() or img_path.suffix.lower() not in _PHOTO_EXTS:
                        continue
                    stem = _SLUG_RE.sub("-", img_path.stem.lower()).strip("-") or "photo"
                    asset = MediaAsset(
                        sha256="",
                        canonical_path=img_path,
                        original_filename=img_path.name,
                        normalized_stem=stem,
                        extension=img_path.suffix.lower(),
                        size_bytes=img_path.stat().st_size,
                        kind=MediaKind.IMAGE,
                    )
                    exported = self._optimizer.export_asset(asset, target_dir)
                    if exported is None:
                        continue
                    rel = exported.relative_to(self._assets_dir).as_posix()
                    web_url = f"/assets/{rel}"
                    if web_url not in existing_urls:
                        title = img_path.stem.replace("-", " ").replace("_", " ").strip().title()
                        album.photos.append(PhotoItem(title=title, image_url=web_url))
                        existing_urls.add(web_url)
                        newly_added += 1

        self._yaml_path.parent.mkdir(parents=True, exist_ok=True)
        self._yaml_path.write_text(
            yaml.safe_dump(catalog.model_dump(mode="json"), sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )

        r2_uploaded = 0
        if upload_to_r2 and newly_added > 0:
            creds = R2Credentials.from_env()
            sync_summary = self._r2_syncer.sync(creds)
            r2_uploaded = sync_summary.uploaded_count

        return PhotoSyncResult(
            albums_count=len(catalog.albums),
            total_photos=sum(len(a.photos) for a in catalog.albums),
            newly_added=newly_added,
            r2_uploaded=r2_uploaded,
        )
