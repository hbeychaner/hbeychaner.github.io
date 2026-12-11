"""Dependency injection composition root for the sitebuilder CLI and services."""

from sitebuilder.config import SiteBuilderConfig, get_config
from sitebuilder.ingest import ContentCleaner, ContentStore, WxrParser
from sitebuilder.media import ImageOptimizer, MigrationService


class Container:
    """Constructs and wires sitebuilder collaborators with explicit constructor injection."""

    def __init__(self, config: SiteBuilderConfig | None = None) -> None:
        self.config = config or get_config()
        self.parser = WxrParser()
        self.cleaner = ContentCleaner()
        self.store = ContentStore(self.config.paths.content_dir)
        self.optimizer = ImageOptimizer(self.config.media)
        self.migration_service = MigrationService(
            config=self.config,
            parser=self.parser,
            cleaner=self.cleaner,
            store=self.store,
            optimizer=self.optimizer,
        )
