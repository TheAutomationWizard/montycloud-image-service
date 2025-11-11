import json
from core.logger import get_logger
from domain.models import UploadRequest, ImageItem
from repositories.s3_repository import S3Repository
from repositories.dynamo_repository import DynamoRepository
from services.image_service import ImageService
log = get_logger(__name__)
_storage = S3Repository()
_meta = DynamoRepository()
_service = ImageService(_storage, _meta)
def _resp(status: int, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}
def _parse_json(event):
    try:
        return json.loads(event.get("body") or "{}")
    except Exception:
        return {}
def lambda_handler(event, context):
    path = event.get("rawPath") or event.get("path", "")
    method = (event.get("requestContext", {}).get("http", {}).get("method") or event.get("httpMethod", "")).upper()
    qs = event.get("queryStringParameters") or {}
    if path.endswith("/images") and method == "POST":
        payload = _parse_json(event)
        try:
            req = UploadRequest(**payload)
            item = _service.upload(req.user_id, req.filename, req.content_type, req.data_base64, req.tags, req.client_request_id)
            return _resp(201, ImageItem(**item).model_dump())
        except Exception as e:
            log.exception("upload failed")
            return _resp(400, {"message": str(e)})
    if path.endswith("/images") and method == "GET":
        user_id = qs.get("user_id")
        tag = qs.get("tag")
        limit = int(qs.get("limit") or 25)
        next_token = qs.get("next_token")
        try:
            if user_id:
                out = _service.list_by_user(user_id=user_id, limit=limit, start_key=json.loads(next_token) if next_token else None)
            elif tag:
                out = _service.list_by_tag(tag=tag, limit=limit, start_key=json.loads(next_token) if next_token else None)
            else:
                out = {"items": [], "next_token": None}
            return _resp(200, out)
        except Exception as e:
            log.exception("list failed")
            return _resp(400, {"message": str(e)})
    if "/images/" in path and method == "GET":
        image_id = path.rstrip("/").split("/")[-1]
        item = _service.get(image_id)
        if not item:
            return _resp(404, {"message": "not found"})
        return _resp(200, ImageItem(**item).model_dump())
    if "/images/" in path and method == "DELETE":
        image_id = path.rstrip("/").split("/")[-1]
        ok = _service.delete(image_id)
        return _resp(204 if ok else 404, {} if ok else {"message": "not found"})
    return _resp(404, {"message": "route not found"})
