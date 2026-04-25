"""AWS helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import ClientError

from escale_pipeline.config import DEFAULT_AWS_PROFILE, DEFAULT_AWS_REGION


def boto3_session(
    profile_name: str = DEFAULT_AWS_PROFILE,
    region_name: str = DEFAULT_AWS_REGION,
) -> boto3.session.Session:
    return boto3.session.Session(profile_name=profile_name, region_name=region_name)


def s3_client(
    profile_name: str = DEFAULT_AWS_PROFILE, region_name: str = DEFAULT_AWS_REGION
) -> Any:
    return boto3_session(profile_name, region_name).client("s3")


def upload_file(client: Any, bucket: str, key: str, path: str | Path) -> None:
    client.upload_file(str(path), bucket, key)


def upload_bytes(
    client: Any,
    bucket: str,
    key: str,
    data: bytes,
    *,
    content_type: str = "application/octet-stream",
) -> None:
    client.put_object(Bucket=bucket, Key=key, Body=data, ContentType=content_type)


def head_object(client: Any, bucket: str, key: str) -> dict[str, Any] | None:
    try:
        return client.head_object(Bucket=bucket, Key=key)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code in {"404", "NoSuchKey", "NotFound"}:
            return None
        raise


def object_exists(client: Any, bucket: str, key: str) -> bool:
    return head_object(client, bucket, key) is not None
