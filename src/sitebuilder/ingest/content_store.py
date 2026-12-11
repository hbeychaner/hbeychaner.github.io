"""Read and write normalized content documents with YAML frontmatter."""

from pathlib import Path

import yaml

from sitebuilder.domain import ContentDocument, ContentFrontmatter, ContentKind

_FRONTMATTER_DELIM = "---"


class ContentStore:
    """Persists and loads Markdown/HTML content documents with YAML frontmatter."""

    def __init__(self, content_dir: Path) -> None:
        self._content_dir = content_dir

    def write_document(self, doc: ContentDocument) -> Path:
        """Write a post or page to its canonical file under content/."""
        target = self._target_path(doc.frontmatter)
        target.parent.mkdir(parents=True, exist_ok=True)
        serialized_meta = yaml.safe_dump(
            doc.frontmatter.model_dump(mode="json"),
            sort_keys=False,
            allow_unicode=True,
        ).strip()
        body = doc.body_html.strip()
        payload = f"{_FRONTMATTER_DELIM}\n{serialized_meta}\n{_FRONTMATTER_DELIM}\n\n{body}\n"
        target.write_text(payload, encoding="utf-8")
        return target

    def load_all(self, kind: ContentKind) -> list[ContentDocument]:
        """Load all documents of the requested kind from content/."""
        subdir = self._subdir_for(kind)
        if not subdir.exists():
            return []
        docs: list[ContentDocument] = []
        for path in sorted(subdir.glob("*.md")):
            docs.append(self.read_document(path))
        if kind == ContentKind.POST:
            docs.sort(key=lambda d: d.frontmatter.published_at, reverse=True)
        return docs

    def read_document(self, path: Path) -> ContentDocument:
        """Read a single YAML-frontmatter document from disk."""
        raw = path.read_text(encoding="utf-8")
        if not raw.startswith(f"{_FRONTMATTER_DELIM}\n"):
            raise ValueError(f"Missing YAML frontmatter in {path}")
        parts = raw.split(f"\n{_FRONTMATTER_DELIM}\n", 1)
        if len(parts) != 2:
            raise ValueError(f"Unterminated YAML frontmatter in {path}")
        yaml_block = parts[0].removeprefix(f"{_FRONTMATTER_DELIM}\n")
        parsed = yaml.safe_load(yaml_block)
        frontmatter = ContentFrontmatter.model_validate(parsed)
        return ContentDocument(
            frontmatter=frontmatter,
            body_html=parts[1].strip(),
            source_path=path,
        )

    def _subdir_for(self, kind: ContentKind) -> Path:
        folder = "posts" if kind == ContentKind.POST else "pages"
        return self._content_dir / folder

    def _target_path(self, fm: ContentFrontmatter) -> Path:
        subdir = self._subdir_for(fm.kind)
        if fm.kind == ContentKind.POST:
            date_prefix = fm.published_at.strftime("%Y-%m-%d")
            return subdir / f"{date_prefix}-{fm.slug}.md"
        return subdir / f"{fm.slug}.md"
