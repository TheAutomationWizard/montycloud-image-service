import base64
import json
import pytest

from src.handlers import images as images_handler


def _event(path, method="GET", body=None, qs=None):
    return {
        "rawPath": path,
        "requestContext": {"http": {"method": method}},
        "queryStringParameters": qs or {},
        "body": json.dumps(body) if isinstance(body, dict) else body,
    }


def test_upload_success(monkeypatch):
    # Use in-memory service fakes by monkeypatching the service dependency
    # Prepare a minimal successful upload
    payload = {
        "filename": "ok.png",
        "content_type": "image/png",
        "user_id": "u1",
        "data_base64": base64.b64encode(b"x").decode("utf-8"),
        "tags": ["a", "b"],
        "client_request_id": "req-123",
    }

    # Spy on service.upload; keep actual service but intercept return
    called = {}

    def fake_upload(user_id, filename, content_type, data_b64, tags, client_request_id):
        called["args"] = (user_id, filename, content_type, data_b64, tuple(tags), client_request_id)
        return {
            "image_id": client_request_id,
            "user_id": user_id,
            "filename": filename,
            "content_type": content_type,
            "tags": list(tags),
            "created_at": "2020-01-01T00:00:00Z",
            "s3_key": "k",
            "download_url": None,
        }

    monkeypatch.setattr(images_handler, "_service", type("S", (), {"upload": staticmethod(fake_upload)})())
    resp = images_handler.lambda_handler(_event("/images", "POST", body=payload), None)
    assert resp["statusCode"] == 201
    body = json.loads(resp["body"])
    assert body["image_id"] == "req-123"
    assert called["args"][0] == "u1"


def test_upload_invalid_payload_returns_400(monkeypatch):
    # Invalid content_type (validated by Pydantic)
    bad_payload = {
        "filename": "x.png",
        "content_type": "image/gif",
        "user_id": "u1",
        "data_base64": base64.b64encode(b"x").decode("utf-8"),
    }
    resp = images_handler.lambda_handler(_event("/images", "POST", body=bad_payload), None)
    assert resp["statusCode"] == 400


def test_upload_service_raises_returns_400(monkeypatch):
    def raise_upload(*_args, **_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(images_handler, "_service", type("S", (), {"upload": staticmethod(raise_upload)})())
    good_payload = {
        "filename": "x.png",
        "content_type": "image/png",
        "user_id": "u1",
        "data_base64": base64.b64encode(b"x").decode("utf-8"),
    }
    resp = images_handler.lambda_handler(_event("/images", "POST", body=good_payload), None)
    assert resp["statusCode"] == 400


def test_list_by_user_and_tag(monkeypatch):
    def list_by_user(user_id, limit, start_key):
        return {"items": [{"image_id": "a1", "user_id": user_id}], "next_token": None}

    def list_by_tag(tag, limit, start_key):
        return {"items": [{"image_id": "b1", "tags": [tag]}], "next_token": None}

    svc = type("S", (), {"list_by_user": staticmethod(list_by_user), "list_by_tag": staticmethod(list_by_tag)})()
    monkeypatch.setattr(images_handler, "_service", svc)

    r1 = images_handler.lambda_handler(_event("/images", "GET", qs={"user_id": "u1"}), None)
    assert r1["statusCode"] == 200
    assert json.loads(r1["body"])["items"][0]["user_id"] == "u1"

    r2 = images_handler.lambda_handler(_event("/images", "GET", qs={"tag": "x"}), None)
    assert r2["statusCode"] == 200
    assert json.loads(r2["body"])["items"][0]["image_id"] == "b1"

    r3 = images_handler.lambda_handler(_event("/images", "GET"), None)
    assert r3["statusCode"] == 200
    assert json.loads(r3["body"]) == {"items": [], "next_token": None}


def test_get_and_delete_routes(monkeypatch):
    def fake_get(image_id):
        if image_id != "ok":
            return None
        return {
            "image_id": image_id,
            "user_id": "u",
            "filename": "f.png",
            "content_type": "image/png",
            "tags": [],
            "created_at": "2020-01-01T00:00:00Z",
            "s3_key": "k",
            "download_url": "https://example/k",
        }

    monkeypatch.setattr(
        images_handler,
        "_service",
        type("S", (), {
            "get": staticmethod(fake_get),
            "delete": staticmethod(lambda image_id: image_id == "ok"),
        })(),
    )

    r1 = images_handler.lambda_handler(_event("/images/ok", "GET"), None)
    assert r1["statusCode"] == 200
    assert json.loads(r1["body"])["image_id"] == "ok"

    r2 = images_handler.lambda_handler(_event("/images/missing", "GET"), None)
    assert r2["statusCode"] == 404

    r3 = images_handler.lambda_handler(_event("/images/ok", "DELETE"), None)
    assert r3["statusCode"] == 204
    assert r3["body"] == json.dumps({})

    r4 = images_handler.lambda_handler(_event("/images/missing", "DELETE"), None)
    assert r4["statusCode"] == 404
    assert json.loads(r4["body"])["message"] == "not found"


