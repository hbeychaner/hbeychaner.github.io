"""Concurrent Cloudflare R2 media uploader using S3-compatible boto3 client."""

import mimetypes
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import TYPE_CHECKING

import boto3
from botocore.config import Config
from dotenv import load_dotenv
from pydantic import BaseModel

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client

_LOCAL_CACHE_CONTROL = "public, max-age=31536000, immutable"
_EXTRA_MIME_TYPES: dict[str, str] = {
    ".webp": "image/webp",
    ".mp4": "video/mp4",
    ".m4a": "audio/mp4",
    ".gif": "image/gif",
    ".pdf": "application/pdf",
}


class R2Credentials(BaseModel):
    """Cloudflare R2 S3-compatible credentials loaded from environment / .env."""

    account_id: str
    bucket: str
    access_key_id: str
    secret_access_key: str
    endpoint_url: str

    @classmethod
    def from_env(cls, dotenv_path: Path = Path(".env")) -> "R2Credentials":
        """Load R2 credentials from .env and process environment."""
        if dotenv_path.exists():
            load_dotenv(dotenv_path, override=False)
        account_id = os.environ.get("R2_ACCOUNT_ID", "").strip()
        bucket = os.environ.get("R2_BUCKET", "").strip()
        access_key = os.environ.get("R2_ACCESS_KEY_ID", "").strip()
        secret_key = os.environ.get("R2_SECRET_ACCESS_KEY", "").strip()
        endpoint = os.environ.get("S3_CLIENT_ENDPOINT", "").strip()
        if not endpoint and account_id:
            endpoint = f"https://{account_id}.r2.cloudflarestorage.com"
        if not all((bucket, access_key, secret_key, endpoint)):
            raise RuntimeError(
                "Missing R2 credentials. Ensure R2_ACCOUNT_ID, R2_BUCKET, "
                "R2_ACCESS_KEY_ID, and R2_SECRET_ACCESS_KEY are set in .env."
            )
        return cls(
            account_id=account_id,
            bucket=bucket,
            access_key_id=access_key,
            secret_access_key=secret_key,
            endpoint_url=endpoint,
        )


class SyncSummary(BaseModel):
    """Result summary for an R2 media sync run."""

    bucket: str
    total_local_files: int
    uploaded_count: int
    skipped_count: int
    uploaded_bytes: int


class R2MediaSyncer:
    """Syncs optimized local assets/media/ files to a Cloudflare R2 bucket."""

    def __init__(self, media_dir: Path, max_workers: int = 8) -> None:
        self._media_dir = media_dir
        self._max_workers = max_workers

    def sync(self, credentials: R2Credentials) -> SyncSummary:
        """Upload new or changed files under assets/media/ to Cloudflare R2."""
        if not self._media_dir.exists():
            return SyncSummary(
                bucket=credentials.bucket,
                total_local_files=0,
                uploaded_count=0,
                skipped_count=0,
                uploaded_bytes=0,
            )

        client = boto3.client(
            "s3",
            endpoint_url=credentials.endpoint_url,
            aws_access_key_id=credentials.access_key_id,
            aws_secret_access_key=credentials.secret_access_key,
            region_name="auto",
            config=Config(
                max_pool_connections=max(16, self._max_workers * 2),
                connect_timeout=15,
                read_timeout=30,
                retries={"max_attempts": 5, "mode": "standard"},
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )

        # Cloudflare R2 occasionally stalls on Expect: 100-continue for small PUTs.
        def _strip_expect(request: object, **_: object) -> None:
            headers = getattr(request, "headers", None)
            if headers is not None and "Expect" in headers:
                del headers["Expect"]

        client.meta.events.register("before-send.s3.PutObject", _strip_expect)
        remote_sizes = self._list_remote_sizes(client, credentials.bucket)
        local_files = [p for p in sorted(self._media_dir.rglob("*")) if p.is_file()]

        to_upload: list[tuple[Path, str, int]] = []
        skipped = 0
        for path in local_files:
            key = path.relative_to(self._media_dir).as_posix()
            size = path.stat().st_size
            if remote_sizes.get(key) == size:
                skipped += 1
            else:
                to_upload.append((path, key, size))

        uploaded_bytes = 0
        if to_upload:
            with ThreadPoolExecutor(max_workers=self._max_workers) as pool:
                futures = [
                    pool.submit(self._upload_one, client, credentials.bucket, path, key, size)
                    for path, key, size in to_upload
                ]
                for future in as_completed(futures):
                    uploaded_bytes += future.result()

        return SyncSummary(
            bucket=credentials.bucket,
            total_local_files=len(local_files),
            uploaded_count=len(to_upload),
            skipped_count=skipped,
            uploaded_bytes=uploaded_bytes,
        )

    def _list_remote_sizes(self, client: "S3Client", bucket: str) -> dict[str, int]:
        sizes: dict[str, int] = {}
        paginator = client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=bucket):
            for obj in page.get("Contents", []):
                key = obj.get("Key")
                size = obj.get("Size")
                if key is not None and size is not None:
                    sizes[key] = size
        return sizes

    def _upload_one(
        self,
        client: "S3Client",
        bucket: str,
        path: Path,
        key: str,
        size: int,
    ) -> int:
        content_type = _EXTRA_MIME_TYPES.get(path.suffix.lower())
        if content_type is None:
            guessed, _ = mimetypes.guess_type(path.name)
            content_type = guessed or "application/octet-stream"
        body = path.read_bytes()
        client.put_object(
            Bucket=bucket,
            Key=key,
            Body=body,
            ContentType=content_type,
            CacheControl=_LOCAL_CACHE_CONTROL,
        )
        return size
