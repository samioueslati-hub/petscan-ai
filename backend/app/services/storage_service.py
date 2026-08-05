from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import boto3

from app.core.config import settings


class StorageService:
    def build_object_key(self, user_id: str, original_filename: str | None) -> str:
        suffix = Path(original_filename or "upload.jpg").suffix.lower() or ".jpg"
        date_path = datetime.now(timezone.utc).strftime("%Y/%m/%d")
        return f"uploads/{user_id}/{date_path}/{uuid4()}{suffix}"

    def save_image(self, image_bytes: bytes, user_id: str, original_filename: str | None, content_type: str) -> str:
        key = self.build_object_key(user_id, original_filename)
        if settings.storage_backend == "s3":
            client = boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                aws_access_key_id=settings.s3_access_key_id,
                aws_secret_access_key=settings.s3_secret_access_key,
            )
            client.put_object(Bucket=settings.s3_bucket, Key=key, Body=image_bytes, ContentType=content_type)
            return f"s3://{settings.s3_bucket}/{key}"

        path = Path(settings.local_storage_path) / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(image_bytes)
        return str(path)

    def delete_image(self, storage_key: str) -> None:
        if settings.storage_backend == "s3":
            client = boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint_url,
                aws_access_key_id=settings.s3_access_key_id,
                aws_secret_access_key=settings.s3_secret_access_key,
            )
            # storage_key for s3 is like "s3://bucket/key" — strip prefix
            key = storage_key.split(f"{settings.s3_bucket}/", 1)[-1]
            client.delete_object(Bucket=settings.s3_bucket, Key=key)
            return

        path = Path(storage_key)
        if path.exists():
            path.unlink()
