from pathlib import Path

from app.core.config import settings


class PrivateStorage:
    """Private document storage supporting local disk (dev) and S3-compatible providers (prod)."""

    def __init__(self) -> None:
        self.backend = settings.storage_backend
        self.local_root = Path(settings.local_storage_path).resolve()
        self.local_root.mkdir(parents=True, exist_ok=True)

    def _safe_local_path(self, key: str) -> Path:
        target = (self.local_root / key).resolve()
        if not str(target).startswith(str(self.local_root)):
            raise ValueError("Invalid storage key path traversal attempt.")
        return target

    def _s3_client(self):
        import boto3  # type: ignore

        return boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url or None,
            region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
        )

    def put_bytes(self, key: str, data: bytes, content_type: str) -> str:
        if self.backend == "s3" and settings.s3_bucket:
            client = self._s3_client()
            client.put_object(
                Bucket=settings.s3_bucket,
                Key=key,
                Body=data,
                ContentType=content_type,
                ACL="private",
            )
            return "s3"
        target = self._safe_local_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return "local"

    def get_bytes(self, key: str, backend_override: str | None = None) -> bytes:
        be = backend_override or self.backend
        if be == "s3" and settings.s3_bucket:
            client = self._s3_client()
            obj = client.get_object(Bucket=settings.s3_bucket, Key=key)
            return obj["Body"].read()
        target = self._safe_local_path(key)
        if not target.exists():
            raise FileNotFoundError(f"Stored document missing: {key}")
        return target.read_bytes()

    def delete(self, key: str, backend_override: str | None = None) -> None:
        be = backend_override or self.backend
        if be == "s3" and settings.s3_bucket:
            client = self._s3_client()
            client.delete_object(Bucket=settings.s3_bucket, Key=key)
            return
        target = self._safe_local_path(key)
        if target.exists():
            target.unlink()


storage = PrivateStorage()
