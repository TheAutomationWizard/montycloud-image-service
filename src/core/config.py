import os
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
LOCALSTACK = os.getenv("LOCALSTACK", "0") == "1"
S3_BUCKET = os.getenv("S3_BUCKET", "images-bucket")
DDB_TABLE = os.getenv("DDB_TABLE", "images-table")
MAX_IMAGE_SIZE_BYTES = int(os.getenv("MAX_IMAGE_SIZE_BYTES", str(10 * 1024 * 1024)))
ALLOWED_CONTENT_TYPES = os.getenv("ALLOWED_CONTENT_TYPES", "image/jpeg,image/png,image/webp").split(",")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
