"""WebP image optimization and asset export helper."""

import shutil
from pathlib import Path

from PIL import Image, ImageOps

from sitebuilder.config import MediaConfig
from sitebuilder.domain import MediaAsset

_RASTER_TO_WEBP_EXTS = frozenset({".jpg", ".jpeg", ".png"})


class ImageOptimizer:
    """Resizes and converts raster images to WebP while copying non-raster assets."""

    def __init__(self, config: MediaConfig) -> None:
        self._config = config

    def export_asset(self, asset: MediaAsset, target_dir: Path) -> Path | None:
        """Optimize or copy a MediaAsset into target_dir, or return None if oversized."""
        max_bytes = self._config.max_file_size_mb * 1024 * 1024
        target_dir.mkdir(parents=True, exist_ok=True)

        if asset.extension in _RASTER_TO_WEBP_EXTS:
            out_path = target_dir / f"{asset.normalized_stem}.webp"
            if out_path.exists():
                return out_path
            self._convert_to_webp(asset.canonical_path, out_path)
            return out_path

        if asset.size_bytes > max_bytes:
            return None

        out_path = target_dir / asset.original_filename
        if not out_path.exists():
            shutil.copy2(asset.canonical_path, out_path)
        return out_path

    def export_bytes_as_webp(self, raw_bytes: bytes, target_path: Path) -> Path:
        """Convert downloaded external image bytes into an optimized WebP file."""
        target_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = target_path.with_suffix(".tmp")
        temp_path.write_bytes(raw_bytes)
        try:
            self._convert_to_webp(temp_path, target_path)
        finally:
            temp_path.unlink(missing_ok=True)
        return target_path

    def _convert_to_webp(self, source: Path, destination: Path) -> None:
        with Image.open(source) as opened:
            img = ImageOps.exif_transpose(opened)
            if img.width > self._config.max_image_width_px:
                ratio = self._config.max_image_width_px / img.width
                new_height = max(1, round(img.height * ratio))
                img = img.resize(
                    (self._config.max_image_width_px, new_height),
                    Image.Resampling.LANCZOS,
                )
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            img.save(destination, format="WEBP", quality=self._config.webp_quality, method=4)
