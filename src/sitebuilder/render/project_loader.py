"""Typed loader for content/projects.yaml."""

from pathlib import Path

import yaml

from sitebuilder.domain import ProjectCatalog


class ProjectLoader:
    """Loads and validates personal project metadata from YAML."""

    def load(self, projects_path: Path) -> ProjectCatalog:
        """Load ProjectCatalog from projects_path, returning an empty catalog if absent."""
        if not projects_path.exists():
            return ProjectCatalog()
        raw = yaml.safe_load(projects_path.read_text(encoding="utf-8"))
        return ProjectCatalog.model_validate(raw or {})
