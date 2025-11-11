import base64
import threading
import pytest

from src.services.image_service import ImageService
from src.repositories.interfaces import IStorageRepository, IMetadataRepository
import src.core.config as core_config


class ThreadSafeStorage(IStorageRepository):
    def __init__(self):
        self._lock = threading.Lock()
        self.objects = {}

    def put_object(self, key, body, content_type):
        with self._lock:
            self.objects[key] = {"body": body, "ct": content_type}

    def generate_presigned_get(self, key, expires_in=3600):
        with self._lock:
            return f"https://example/{key}" if key in self.objects else None

    def delete_object(self, key):
        with self._lock:
            self.objects.pop(key, None)


class ThreadSafeMeta(IMetadataRepository):
    def __init__(self):
        self._lock = threading.Lock()
        self.store = {}

    def put_item(self, item):
        with self._lock:
            self.store[item["image_id"]] = dict(item)

    def get_item(self, image_id):
        with self._lock:
            return self.store.get(image_id)

    def delete_item(self, image_id):
        with self._lock:
            self.store.pop(image_id, None)

    def query_by_user(self, user_id, limit, start_key):
        with self._lock:
            items = [v for v in self.store.values() if v["user_id"] == user_id][:limit]
            return {"items": items, "last_evaluated_key": None}

    def scan_by_tag(self, tag, limit, start_key):
        with self._lock:
            items = [v for v in self.store.values() if tag in v.get("tags", [])][:limit]
            return {"items": items, "last_evaluated_key": None}


def _make_service():
    return ImageService(ThreadSafeStorage(), ThreadSafeMeta())


def test_upload_rejects_oversized(monkeypatch):
    # Patch the value in the service module (it imported the constant at import time)
    monkeypatch.setattr("src.services.image_service.MAX_IMAGE_SIZE_BYTES", 2, raising=False)
    svc = _make_service()
    data = base64.b64encode(b"123").decode("utf-8")
    with pytest.raises(ValueError):
        svc.upload("u1", "a.png", "image/png", data, ["t"], "id-1")


def test_get_nonexistent_returns_none():
    svc = _make_service()
    assert svc.get("does-not-exist") is None


def test_delete_nonexistent_returns_false():
    svc = _make_service()
    assert svc.delete("missing") is False


def test_delete_then_get_returns_none():
    svc = _make_service()
    payload = base64.b64encode(b"img").decode("utf-8")
    item = svc.upload("u1", "x.png", "image/png", payload, ["a"], "iid-1")
    assert svc.delete(item["image_id"]) is True
    assert svc.get(item["image_id"]) is None


def test_list_filters_by_user_and_tag():
    svc = _make_service()
    payload = base64.b64encode(b"d").decode("utf-8")
    svc.upload("u1", "a.png", "image/png", payload, ["x", "y"], "a1")
    svc.upload("u2", "b.png", "image/png", payload, ["x"], "a2")
    svc.upload("u1", "c.png", "image/png", payload, ["z"], "a3")
    by_user = svc.list_by_user("u1")
    assert {i["image_id"] for i in by_user["items"]} == {"a1", "a3"}
    by_tag = svc.list_by_tag("x")
    assert {i["image_id"] for i in by_tag["items"]} == {"a1", "a2"}


def test_presigned_url_passthrough_none_ok():
    class StorageReturnsNone(ThreadSafeStorage):
        def generate_presigned_get(self, key, expires_in=3600):
            return None

    svc = ImageService(StorageReturnsNone(), ThreadSafeMeta())
    payload = base64.b64encode(b"d").decode("utf-8")
    item = svc.upload("u1", "a.png", "image/png", payload, ["x"], "z1")
    got = svc.get(item["image_id"])
    assert "download_url" in got
    assert got["download_url"] is None


