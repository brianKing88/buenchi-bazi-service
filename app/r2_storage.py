"""Cloudflare R2 (S3-compatible) uploader for generated BaZi PDF reports."""

from __future__ import annotations

import os
from typing import Optional
import boto3
from botocore.config import Config


def upload_pdf_to_r2(pdf_bytes: bytes, object_key: str) -> Optional[dict[str, str]]:
    """Upload PDF bytes to Cloudflare R2 if S3/R2 env vars are configured.

    Returns None when R2 credentials are not configured (safe local/dev degradation).
    """
    endpoint = os.getenv("S3_ENDPOINT", "").strip()
    bucket = os.getenv("S3_BUCKET", "").strip()
    access_key = os.getenv("S3_ACCESS_KEY_ID", "").strip()
    secret_key = os.getenv("S3_SECRET_ACCESS_KEY", "").strip()

    if not all([endpoint, bucket, access_key, secret_key]):
        return None

    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=os.getenv("S3_REGION", "auto"),
        config=Config(signature_version="s3v4"),
    )

    client.put_object(
        Bucket=bucket,
        Key=object_key,
        Body=pdf_bytes,
        ContentType="application/pdf",
    )

    base_url = os.getenv("S3_FILE_URL", "").rstrip("/")
    file_url = f"{base_url}/{object_key}" if base_url else f"{endpoint}/{bucket}/{object_key}"
    return {"bucket": bucket, "key": object_key, "url": file_url}
