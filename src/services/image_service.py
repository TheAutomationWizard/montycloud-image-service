import base64, uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from repositories.interfaces import IStorageRepository, IMetadataRepository
from core.config import MAX_IMAGE_SIZE_BYTES
from core.logger import get_logger
log = get_logger(__name__)
class ImageService:
    def __init__(self, storage_repo: IStorageRepository, meta_repo: IMetadataRepository):
        self.storage = storage_repo
        self.meta = meta_repo
    def _now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat() + "Z"
    def _make_s3_key(self, user_id: str, image_id: str, filename: str) -> str:
        ymd = datetime.now(timezone.utc).strftime("%Y/%m/%d")
        return f"{user_id}/{ymd}/{image_id}-{filename}"
    def upload(self, user_id: str, filename: str, content_type: str, data_b64: str, tags: Optional[List[str]], client_request_id: Optional[str]) -> Dict[str, Any]:
        raw = base64.b64decode(data_b64)
        if len(raw) > MAX_IMAGE_SIZE_BYTES:
            raise ValueError("image too large")
        image_id = client_request_id or str(uuid.uuid4())
        s3_key = self._make_s3_key(user_id, image_id, filename)
        self.storage.put_object(key=s3_key, body=raw, content_type=content_type)
        item = {
            "image_id": image_id,
            "user_id": user_id,
            "filename": filename,
            "content_type": content_type,
            "tags": tags or [],
            "created_at": self._now_iso(),
            "s3_key": s3_key,
        }
        self.meta.put_item(item)
        return item
    def get(self, image_id: str) -> Optional[Dict[str, Any]]:
        item = self.meta.get_item(image_id)
        if not item:
            return None
        item = dict(item)
        item["download_url"] = self.storage.generate_presigned_get(item["s3_key"])
        return item
    def delete(self, image_id: str) -> bool:
        item = self.meta.get_item(image_id)
        if not item:
            return False
        self.storage.delete_object(item["s3_key"])
        self.meta.delete_item(image_id)
        return True
    def list_by_user(self, user_id: str, limit: int = 25, start_key: Optional[dict] = None):
        return self.meta.query_by_user(user_id=user_id, limit=limit, start_key=start_key)


    def list_by_tag(self, tag: str, limit: int = 25, start_key: Optional[dict] = None) -> Dict[str, Any]:
        """Return items that contain `tag` in their tags list.
        Delegates to the metadata repository's scan_by_tag implementation.
        """
        return self.meta.scan_by_tag(tag=tag, limit=limit, start_key=start_key)

