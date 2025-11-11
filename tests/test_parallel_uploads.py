import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from src.services.image_service import ImageService
from src.repositories.interfaces import IStorageRepository, IMetadataRepository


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


def test_parallel_uploads_thread_safety():
    storage = ThreadSafeStorage()
    meta = ThreadSafeMeta()
    svc = ImageService(storage, meta)

    payload = base64.b64encode(b"image-bytes").decode("utf-8")

    def do_upload(n: int):
        uid = f"user-{n % 3}"
        req_id = f"img-{n}"
        return svc.upload(uid, f"f{n}.png", "image/png", payload, ["t", f"t{n%2}"], req_id)

    total = 50
    results = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(do_upload, i) for i in range(total)]
        for f in as_completed(futs):
            results.append(f.result())

    assert len(results) == total
    # Ensure metadata and storage have same number of entries and no overwrites happened
    assert len(meta.store) == total
    assert len(storage.objects) == total
    # Spot-check a few items retrievable and have presigned URLs
    for i in [0, total // 2, total - 1]:
        got = svc.get(f"img-{i}")
        assert got is not None and got["download_url"]


