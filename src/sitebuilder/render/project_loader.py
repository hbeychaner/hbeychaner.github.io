"""Typed YAML loaders for projects, music, and photography catalogs."""

from pathlib import Path

import yaml

from sitebuilder.domain import MusicCatalog, PhotographyCatalog, ProjectCatalog


class ProjectLoader:
    """Loads and validates personal project metadata from YAML."""

    def load(self, projects_path: Path) -> ProjectCatalog:
        """Load ProjectCatalog from projects_path, returning an empty catalog if absent."""
        if not projects_path.exists():
            return ProjectCatalog()
        raw = yaml.safe_load(projects_path.read_text(encoding="utf-8"))
        return ProjectCatalog.model_validate(raw or {})


class MusicLoader:
    """Loads and validates music releases from content/music.yaml."""

    def load(self, music_path: Path) -> MusicCatalog:
        """Load MusicCatalog from music_path, returning a default catalog if absent."""
        if not music_path.exists():
            return MusicCatalog()
        raw = yaml.safe_load(music_path.read_text(encoding="utf-8"))
        return MusicCatalog.model_validate(raw or {})


class PhotographyLoader:
    """Loads and validates photography portfolio albums from content/photography.yaml."""

    def load(self, photography_path: Path) -> PhotographyCatalog:
        """Load PhotographyCatalog from photography_path, returning an empty catalog if absent."""
        if not photography_path.exists():
            return PhotographyCatalog()
        raw = yaml.safe_load(photography_path.read_text(encoding="utf-8"))
        return PhotographyCatalog.model_validate(raw or {})
