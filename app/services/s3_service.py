"""
S3 service: presigned URLs, object upload/download.
"""
from typing import Optional

import boto3
from botocore.exceptions import ClientError

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class S3Service:
    def __init__(self) -> None:
        self._client = boto3.client("s3", region_name=settings.AWS_REGION)
        self._bucket = settings.S3_BUCKET_NAME

    def generate_presigned_upload(
        self,
        key: str,
        content_type: str = "application/octet-stream",
        expires_in: int = 3600,
    ) -> str:
        """Return a presigned PUT URL for direct browser-to-S3 upload."""
        try:
            url = self._client.generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": self._bucket,
                    "Key": key,
                    "ContentType": content_type,
                },
                ExpiresIn=expires_in,
            )
            logger.info("Generated presigned upload URL", key=key)
            return url
        except ClientError as e:
            logger.error("Failed to generate presigned URL", error=str(e), key=key)
            raise

    def generate_presigned_download(
        self,
        key: str,
        expires_in: int = 3600,
    ) -> str:
        """Return a presigned GET URL to download a private object."""
        try:
            return self._client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._bucket, "Key": key},
                ExpiresIn=expires_in,
            )
        except ClientError as e:
            logger.error("Failed to generate presigned download URL", error=str(e), key=key)
            raise

    def delete_object(self, key: str) -> None:
        """Delete an object from S3."""
        try:
            self._client.delete_object(Bucket=self._bucket, Key=key)
            logger.info("Deleted S3 object", key=key)
        except ClientError as e:
            logger.error("Failed to delete S3 object", error=str(e), key=key)
            raise
