"""CLI entrypoint for WordPress migration, auditing, and static site generation."""

import argparse
import json
from pathlib import Path

from sitebuilder.container import Container
from sitebuilder.media import R2Credentials


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sitebuilder",
        description="WordPress migration and HTML5 UP Dimension static site builder.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    migrate_cmd = subparsers.add_parser(
        "migrate",
        help="Parse WordPress WXR XML, deduplicate/optimize media, and write content/.",
    )
    migrate_cmd.add_argument(
        "--mirror-external",
        action="store_true",
        help="Download and mirror live external Blogger/Google images locally as WebP.",
    )
    migrate_cmd.add_argument(
        "--report-path",
        type=Path,
        default=Path("data/media_audit_report.json"),
        help="Output path for the JSON media audit report.",
    )

    subparsers.add_parser(
        "build",
        help="Render content/, projects.yaml, and Dimension templates into dist/.",
    )
    subparsers.add_parser(
        "build-cv",
        help="Compile cv/resume.tex via xelatex or tectonic into assets/custom/cv.pdf.",
    )
    subparsers.add_parser(
        "sync-media",
        help="Upload optimized assets/media/ files to Cloudflare R2 using .env credentials.",
    )
    subparsers.add_parser(
        "sync-photos",
        help="Optimize data/photos/<album>/ into WebP, update photography.yaml, and upload to R2.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the sitebuilder CLI."""
    args = _build_parser().parse_args(argv)
    container = Container()

    if args.command == "migrate":
        report = container.migration_service.run(mirror_external=bool(args.mirror_external))
        report_path: Path = args.report_path
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(
            f"Migration complete: {report.raw_file_count} raw -> "
            f"{report.unique_file_count} unique media files; "
            f"optimized size {report.optimized_total_bytes / (1024 * 1024):.1f} MB; "
            f"resolved_local={report.resolved_local_count}, "
            f"mirrored_external={report.mirrored_external_count}, "
            f"broken_local={report.broken_local_count}, "
            f"broken_external={report.broken_external_count}."
        )
        return 0

    if args.command == "build":
        summary = container.renderer.build()
        print(
            f"Built static site in {summary.dist_dir}: "
            f"{summary.post_count} posts ({summary.mapped_post_count} mapped), "
            f"{summary.page_count} pages, {summary.project_count} projects."
        )
        return 0

    if args.command == "build-cv":
        result = container.cv_compiler.compile()
        print(
            f"Compiled CV using {result.compiler.value}: "
            f"{result.source_tex} -> {result.output_pdf} ({result.size_bytes} bytes)."
        )
        return 0

    if args.command == "sync-media":
        creds = R2Credentials.from_env()
        sync_result = container.r2_syncer.sync(creds)
        print(
            f"Synced to R2 bucket '{sync_result.bucket}': "
            f"{sync_result.uploaded_count} uploaded "
            f"({sync_result.uploaded_bytes / (1024 * 1024):.1f} MB), "
            f"{sync_result.skipped_count} unchanged / {sync_result.total_local_files} total."
        )
        return 0

    if args.command == "sync-photos":
        photo_res = container.photo_syncer.sync(upload_to_r2=True)
        print(
            f"Photography sync complete: {photo_res.albums_count} albums, "
            f"{photo_res.total_photos} total photos "
            f"({photo_res.newly_added} newly added, {photo_res.r2_uploaded} uploaded to R2)."
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
