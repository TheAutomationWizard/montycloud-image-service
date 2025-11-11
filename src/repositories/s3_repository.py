import os
import boto3
from botocore.config import Config
from typing import Optional

# Defaults
DEFAULT_REGION = os.environ.get("AWS_DEFAULT_REGION") or os.environ.get("AWS_REGION") or "us-east-1"
DEFAULT_S3_BUCKET = os.environ.get("S3_BUCKET", "images-bucket")

def _make_client(service_name: str):
    """Create a boto3 client. When LOCALSTACK is enabled, target LOCALSTACK_ENDPOINT
    and pass explicit (dummy) credentials so containers call LocalStack instead of real AWS.
    This function uses path-style addressing for S3 to avoid virtual-host DNS issues
    when working with LocalStack and Docker.
    """
    region = os.environ.get("AWS_DEFAULT_REGION") or os.environ.get("AWS_REGION") or "us-east-1"
    localstack_flag = str(os.environ.get("LOCALSTACK", "0")).lower() in ("1", "true", "yes")

    aws_config = Config(
        region_name=region,
        signature_version="s3v4",
        s3={"addressing_style": "path"},
    )

    if localstack_flag:
        endpoint = os.environ.get("LOCALSTACK_ENDPOINT", None)
        # Heuristic: when running in docker, prefer service name; when local, prefer localhost
        if not endpoint:
            if os.environ.get("RUNNING_IN_DOCKER", "0") in ("1", "true", "yes"):
                endpoint = "http://localstack:4566"
            else:
                endpoint = "http://localhost:4566"

        # Ensure dummy creds exist
        os.environ.setdefault("AWS_ACCESS_KEY_ID", "test")
        os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test")
        os.environ.setdefault("AWS_SESSION_TOKEN", "test")

        return boto3.client(
            service_name,
            endpoint_url=endpoint,
            aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
            aws_session_token=os.environ.get("AWS_SESSION_TOKEN"),
            config=aws_config,
            region_name=region,
        )

    # Production / default client (uses normal AWS credential chain)
    return boto3.client(service_name, config=aws_config, region_name=region)


# Backwards-compatible alias used by tests/fixtures
_client = _make_client

class S3Repository:
    def __init__(self, bucket: Optional[str] = None):
        self.bucket = bucket or os.environ.get("S3_BUCKET") or DEFAULT_S3_BUCKET
        self._s3 = _make_client("s3")

    def upload_bytes(self, key: str, data: bytes, content_type: Optional[str] = None):
        extra = {}
        if content_type:
            extra["ContentType"] = content_type
        return self._s3.put_object(Bucket=self.bucket, Key=key, Body=data, **extra)

    def download_bytes(self, key: str) -> bytes:
        resp = self._s3.get_object(Bucket=self.bucket, Key=key)
        return resp["Body"].read()

    def generate_presigned_get(self, key: str, expires_in: int = 900) -> str:
        try:
            return self._s3.generate_presigned_url(
                "get_object", Params={"Bucket": self.bucket, "Key": key}, ExpiresIn=expires_in
            )
        except Exception:
            endpoint = os.environ.get("LOCALSTACK_ENDPOINT", "http://localhost:4566")
            # Best-effort fallback
            return f"{endpoint}/{self.bucket}/{key}"

    def delete_object(self, key: str):
        return self._s3.delete_object(Bucket=self.bucket, Key=key)


    # Compatibility wrapper used by ImageService
    def put_object(self, key: str, body: bytes, content_type: Optional[str] = None):
        """Store raw bytes into S3 using put_object. Matches interface expected by ImageService."""
        extra = {}
        if content_type:
            extra["ContentType"] = content_type
        return self._s3.put_object(Bucket=self.bucket, Key=key, Body=body, **extra)

    def get_object_bytes(self, key: str) -> bytes:
        """Return the raw bytes for the given key (convenience wrapper)."""
        resp = self._s3.get_object(Bucket=self.bucket, Key=key)
        return resp["Body"].read()
