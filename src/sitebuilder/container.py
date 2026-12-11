"""Dependency injection composition root for the sitebuilder CLI and services."""

from sitebuilder.config import SiteBuilderConfig, get_config
from sitebuilder.cv import CvCompiler
from sitebuilder.geo import LocationResolver
from sitebuilder.ingest import BloggerParser, ContentCleaner, ContentStore, WxrParser
from sitebuilder.media import ImageOptimizer, MigrationService, R2MediaSyncer
from sitebuilder.render import ProjectLoader, SiteRenderer


class Container:
    """Constructs and wires sitebuilder collaborators with explicit constructor injection."""

    def __init__(self, config: SiteBuilderConfig | None = None) -> None:
        self.config = config or get_config()
        self.parser = WxrParser()
        self.blogger_parser = BloggerParser()
        self.cleaner = ContentCleaner()
        self.store = ContentStore(self.config.paths.content_dir)
        self.optimizer = ImageOptimizer(self.config.media)
        self.project_loader = ProjectLoader()
        self.location_resolver = LocationResolver()
        self.cv_compiler = CvCompiler(self.config.cv)
        self.r2_syncer = R2MediaSyncer(self.config.paths.assets_dir / "media")
        self.migration_service = MigrationService(
            config=self.config,
            parser=self.parser,
            blogger_parser=self.blogger_parser,
            cleaner=self.cleaner,
            store=self.store,
            optimizer=self.optimizer,
        )
        self.renderer = SiteRenderer(
            config=self.config,
            store=self.store,
            project_loader=self.project_loader,
            location_resolver=self.location_resolver,
        )
