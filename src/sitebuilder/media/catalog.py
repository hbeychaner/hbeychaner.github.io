"""SHA-256 deduplicating media catalog and multi-stage filename resolver."""

import hashlib
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

from sitebuilder.domain import MediaAsset, MediaKind

_IMAGE_EXTS = frozenset({".jpg", ".jpeg", ".png", ".gif", ".webp"})
_VIDEO_EXTS = frozenset({".mp4", ".mov", ".webm"})
_AUDIO_EXTS = frozenset({".m4a", ".mp3", ".ogg", ".wav"})
_DOC_EXTS = frozenset({".pdf", ".docx", ".doc"})
_SIZE_SUFFIX_RE = re.compile(r"-\d+x\d+$")
_EDIT_SUFFIX_RE = re.compile(r"-e\d{10,}$")
_SCALED_SUFFIX_RE = re.compile(r"-scaled$")
_COPY_SUFFIX_RE = re.compile(r"(?:-(?:1|2|3)|\(\d+\))$")
_CROP_PREFIX_RE = re.compile(r"^crop-\d+-\d+-\d+-\d+-\d+-")
_IGNORED_MEDIA_EXTS = frozenset({".json", ".csv", ".txt", ".html", ".xml", ".atom"})


def normalize_media_stem(filename: str) -> str:
    """Normalize a WordPress media filename to its canonical lowercase stem."""
    clean_name = unquote(filename).strip().lower()
    stem = Path(clean_name).stem
    stem = _CROP_PREFIX_RE.sub("", stem)
    # Iteratively strip WordPress resize, edit, scaled, and re-import copy suffixes.
    for _ in range(4):
        prev = stem
        stem = _SIZE_SUFFIX_RE.sub("", stem)
        stem = _EDIT_SUFFIX_RE.sub("", stem)
        stem = _SCALED_SUFFIX_RE.sub("", stem)
        stem = _COPY_SUFFIX_RE.sub("", stem)
        if stem == prev:
            break
    return stem


def classify_media_kind(extension: str) -> MediaKind:
    """Classify a file extension into a MediaKind enum member."""
    ext = extension.lower()
    if ext in _IMAGE_EXTS:
        return MediaKind.IMAGE
    if ext in _VIDEO_EXTS:
        return MediaKind.VIDEO
    if ext in _AUDIO_EXTS:
        return MediaKind.AUDIO
    if ext in _DOC_EXTS:
        return MediaKind.DOCUMENT
    return MediaKind.OTHER


class MediaCatalog:
    """Indexes and deduplicates raw media export files for deterministic resolution."""

    def __init__(self, assets: list[MediaAsset], raw_count: int, raw_bytes: int) -> None:
        self._assets = assets
        self._raw_count = raw_count
        self._raw_bytes = raw_bytes
        self._by_filename: dict[str, MediaAsset] = {}
        self._by_stem: dict[str, list[MediaAsset]] = {}
        for asset in assets:
            self._by_filename[asset.original_filename.lower()] = asset
            for dup in asset.duplicate_filenames:
                self._by_filename[dup.lower()] = asset
            self._by_stem.setdefault(asset.normalized_stem, []).append(asset)

    @classmethod
    def from_directory(cls, media_dir: Path) -> "MediaCatalog":
        """Scan a single media export directory and deduplicate files by SHA-256."""
        return cls.from_directories([media_dir])

    @classmethod
    def from_directories(cls, media_dirs: list[Path]) -> "MediaCatalog":
        """Scan one or more media export directories and deduplicate files by SHA-256."""
        grouped: dict[str, list[Path]] = {}
        raw_count = 0
        raw_bytes = 0
        for media_dir in media_dirs:
            if not media_dir.exists():
                continue
            for path in sorted(media_dir.rglob("*")):
                if not path.is_file():
                    continue
                if path.suffix.lower() in _IGNORED_MEDIA_EXTS:
                    continue
                raw_count += 1
                raw_bytes += path.stat().st_size
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                grouped.setdefault(digest, []).append(path)

        assets: list[MediaAsset] = []
        for digest, paths in grouped.items():
            # Prefer the shortest filename (without -1 / -scaled duplicates) as canonical.
            ordered = sorted(paths, key=lambda p: (len(p.name), p.name.lower()))
            canonical = ordered[0]
            ext = canonical.suffix.lower()
            assets.append(
                MediaAsset(
                    sha256=digest,
                    canonical_path=canonical,
                    original_filename=canonical.name,
                    normalized_stem=normalize_media_stem(canonical.name),
                    extension=ext,
                    size_bytes=canonical.stat().st_size,
                    kind=classify_media_kind(ext),
                    duplicate_filenames=[p.name for p in ordered[1:]],
                )
            )
        return cls(assets, raw_count, raw_bytes)

    @property
    def raw_file_count(self) -> int:
        return self._raw_count

    @property
    def unique_file_count(self) -> int:
        return len(self._assets)

    @property
    def raw_total_bytes(self) -> int:
        return self._raw_bytes

    @property
    def unique_total_bytes(self) -> int:
        return sum(asset.size_bytes for asset in self._assets)

    def resolve_url(self, url: str) -> MediaAsset | None:
        """Resolve a WordPress upload URL or filename to a deduplicated local MediaAsset."""
        parsed = urlparse(url)
        raw_name = unquote(Path(parsed.path).name).strip()
        if not raw_name:
            return None

        lower_name = raw_name.lower()
        exact = self._by_filename.get(lower_name)
        if exact is not None:
            return exact

        stem = normalize_media_stem(raw_name)
        candidates = self._by_stem.get(stem)
        if not candidates:
            return None

        # Prefer matching extension; otherwise return the largest (highest-res) image candidate.
        target_ext = Path(lower_name).suffix
        same_ext = [c for c in candidates if c.extension == target_ext]
        pool = same_ext or candidates
        return max(pool, key=lambda a: a.size_bytes)
