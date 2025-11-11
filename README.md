## 🚀 MontyCloud Image Service

Robust, scalable image upload and metadata service built for AWS serverless:
- API Gateway + Lambda for the API layer
- S3 for object storage
- DynamoDB for metadata
- Python 3.10+ compatible, Python 3.7+ language features
- Fully tested: unit, concurrency, and moto-backed integration tests
- Local development via LocalStack and AWS SAM


---

## 🧭 Table of Contents
- Overview
- Architecture
- API Reference
- Quickstart
- Local Development (LocalStack + SAM)
- Testing
- Configuration
- Docker
- Troubleshooting

---

## 📘 Overview
An Instagram-like image microservice responsible for:
- Uploading base64-encoded images and storing to S3
- Persisting image metadata to DynamoDB
- Listing images with filters (by user_id and by tag)
- Getting a specific image’s metadata (with a presigned URL)
- Deleting an image and metadata

Key goals:
- Simplicity, readability, and maintainability
- Clear separation of concerns: handlers → services → repositories
- Testability (pure unit tests, plus repository integration tests with moto)

---

## 🏗️ Architecture
- Handlers (Lambda/API):
  - `src/handlers/images.py`
- Domain models:
  - `src/domain/models.py`
- Services (business logic):
  - `src/services/image_service.py`
- Repositories (AWS integrations):
  - `src/repositories/s3_repository.py`
  - `src/repositories/dynamo_repository.py`
  - Interfaces in `src/repositories/interfaces.py`
- Core config/logging:
  - `src/core/config.py`, `src/core/logger.py`

Data flow:
1) Handler validates/parses request → calls service
2) Service writes image bytes to S3, metadata to DynamoDB
3) Service returns normalized metadata and presigned URL for retrieval

---

## 📚 API Reference
Base path: `/images`

- POST `/images`
  - Body (JSON): `user_id`, `filename`, `content_type` (image/jpeg|png|webp), `data_base64`, optional `tags` (list), optional `client_request_id`
  - Response: 201 Created, JSON of `ImageItem`
- GET `/images?user_id={id}` or `/images?tag={tag}`
  - Returns items filtered by user or tag; supports `limit` and `next_token` placeholders
- GET `/images/{image_id}`
  - Returns single `ImageItem` including `download_url`
  - 404 if not found
- DELETE `/images/{image_id}`
  - 204 if deleted, 404 if not found

Example upload payload generator:

```bash
FILE=sample.png
B64=$(base64 -w0 "$FILE" 2>/dev/null || base64 "$FILE")
cat > payload.json <<JSON
{
  "user_id": "test-user",
  "filename": "$FILE",
  "content_type": "image/png",
  "data_base64": "$B64",
  "tags": ["test"]
}
JSON
```

---

## ⚡ Quickstart
1) Create and activate a venv:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

2) Install dependencies:
```bash
pip install -r requirements.txt
```

3) Run unit and integration tests:
```bash
pytest -q
```

---

## 🧪 Testing
Test suite highlights:
- Unit tests for service edge cases: `tests/test_image_service_edge_cases.py`
- Unit tests for handler behavior: `tests/test_handlers_images_unit.py`
- Concurrency test using thread-safe in-memory fakes: `tests/test_parallel_uploads.py`
- Moto-backed integration test for S3+DynamoDB: `tests/test_integration_moto.py`

Common commands:
```bash
# All tests
pytest -q

# Only unit tests
pytest -q tests/test_image_service_edge_cases.py tests/test_handlers_images_unit.py

# Concurrency test
pytest -q tests/test_parallel_uploads.py

# Integration (moto)
pytest -q tests/test_integration_moto.py
```

Optional speed-up:
```bash
pip install pytest-xdist
pytest -q -n auto
```

---

## 🧑‍💻 Local Development (LocalStack + SAM)
Requirements:
- Docker Desktop
- AWS SAM CLI
- `awscli` for convenience (optional)

1) Start LocalStack:
```bash
docker-compose up -d localstack
# or
docker run -d --name localstack -p 4566:4566 localstack/localstack
```

2) Environment variables:
- See `env.json` for defaults. Mac setup uses `host.docker.internal`; Linux typically uses `localhost`.
  - `AWS_ACCESS_KEY_ID=test`
  - `AWS_SECRET_ACCESS_KEY=test`
  - `LOCALSTACK_ENDPOINT=http://host.docker.internal:4566` (macOS) or `http://localhost:4566` (Linux)
  - `S3_BUCKET=images-bucket`
  - `DDB_TABLE=images-table`
  - `LOCALSTACK=1`

3) Create the S3 bucket (from host shell):
```bash
export AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test
aws --endpoint-url=${LOCALSTACK_ENDPOINT:-http://localhost:4566} s3 mb s3://images-bucket
```

4) Start the API locally with SAM:
```bash
sam local start-api --env-vars env.json
```

5) Upload using JSON + base64 (recommended for local):
```bash
curl -v -X POST "http://127.0.0.1:3000/images" \
  -H "Content-Type: application/json" \
  --data-binary @payload.json
```

Note: Using `multipart/form-data` with `sam local start-api` can be unreliable for binary payloads. Prefer the base64 JSON format above in local dev.

---

## ⚙️ Configuration
Key settings in `src/core/config.py`:
- `AWS_REGION` (default: us-east-1)
- `LOCALSTACK` (1 enables LocalStack mode)
- `S3_BUCKET` (default: images-bucket)
- `DDB_TABLE` (default: images-table)
- `MAX_IMAGE_SIZE_BYTES` (default: 10 MiB)
- `ALLOWED_CONTENT_TYPES` (default: image/jpeg,image/png,image/webp)

Override by environment variables or via `env.json` with SAM.

---

## 🐳 Docker
Lightweight image context is enforced via `.dockerignore`.

Build:
```bash
docker build -t montycloud7:latest .
```

Run (example environment; adjust as needed):
```bash
docker run --rm -p 3000:3000 \
  -e AWS_REGION=us-east-1 \
  -e S3_BUCKET=images-bucket \
  -e DDB_TABLE=images-table \
  montycloud7:latest
```

Note: For dev, `sam local start-api` is recommended to emulate API Gateway+Lambda locally.

---

## 🧹 Housekeeping
- Backup files were removed from `src/` (e.g., `*.bak`, `*.localbak`, `*.prepatch`)
- `.gitignore` excludes Python build artefacts, venvs, caches, editor files, local env files, and PNGs (`*.png`)
- `.dockerignore` prunes dev-only content for smaller images

---

## 🛠️ Troubleshooting
- Imports fail in tests with `ModuleNotFoundError: src`: ensure `pytest.ini` and `tests/conftest.py` are present; or set `export PYTHONPATH=$(pwd)`.
- LocalStack connectivity:
  - Mac: `LOCALSTACK_ENDPOINT=http://host.docker.internal:4566`
  - Linux: `LOCALSTACK_ENDPOINT=http://localhost:4566`
- Presigned URLs in LocalStack:
  - When presigning fails, the repository falls back to a best-effort URL using `LOCALSTACK_ENDPOINT`.
- Large file errors:
  - Tune `MAX_IMAGE_SIZE_BYTES` to desired limit.

---

## 📂 Project Layout
- `src/handlers/images.py`: Lambda handler routing for the API
- `src/services/image_service.py`: Core business logic
- `src/repositories/`: S3 and DynamoDB repository implementations + interfaces
- `src/domain/models.py`: Pydantic models (`UploadRequest`, `ImageItem`)
- `tests/`: Unit, handler, concurrency, and moto integration tests
- `template.yaml`: AWS SAM template
- `docker-compose.yml`: LocalStack composition
- `scripts/bootstrap_localstack.sh`: Helper for bootstrapping LocalStack (optional)

---


