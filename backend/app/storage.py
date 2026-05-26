"""Storage abstraction.

Two backends behind one interface:
- LocalStorage: writes to disk. Default for dev. Lost on restart in cloud.
- S3Storage: any S3-compatible object store (Cloudflare R2, Supabase Storage,
  AWS S3, Backblaze B2, MinIO). Selected when STORAGE_BACKEND=s3.

The rest of the app only sees `storage.save(key, data)`,
`storage.open(key)`, `storage.delete(key)`.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import BinaryIO, Protocol

from .config import settings


class Storage(Protocol):
    def save(self, key: str, data: BinaryIO) -> str: ...
    def open(self, key: str) -> BinaryIO: ...
    def delete(self, key: str) -> None: ...
    def exists(self, key: str) -> bool: ...


class LocalStorage:
    def __init__(self, root: str) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _p(self, key: str) -> Path:
        return self.root / key

    def save(self, key: str, data: BinaryIO) -> str:
        p = self._p(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "wb") as out:
            shutil.copyfileobj(data, out)
        return key

    def open(self, key: str) -> BinaryIO:
        return open(self._p(key), "rb")

    def delete(self, key: str) -> None:
        try:
            os.remove(self._p(key))
        except FileNotFoundError:
            pass

    def exists(self, key: str) -> bool:
        return self._p(key).exists()


class S3Storage:
    """Works with any S3-compatible API: R2, Supabase, AWS, B2, MinIO."""

    def __init__(self) -> None:
        import boto3  # lazy import so local dev doesn't need boto3 installed

        self.bucket = settings.s3_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url or None,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
            region_name=settings.s3_region or "auto",
        )

    def save(self, key: str, data: BinaryIO) -> str:
        self.client.upload_fileobj(data, self.bucket, key)
        return key

    def open(self, key: str) -> BinaryIO:
        import io

        buf = io.BytesIO()
        self.client.download_fileobj(self.bucket, key, buf)
        buf.seek(0)
        return buf

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:
            return False


def get_storage() -> Storage:
    if settings.storage_backend == "s3":
        return S3Storage()
    return LocalStorage(settings.storage_dir)


storage: Storage = get_storage()
