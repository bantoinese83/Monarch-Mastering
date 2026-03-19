from __future__ import annotations

import io

from backend.main import app
from fastapi.testclient import TestClient


def test_health() -> None:
    with TestClient(app) as client:
        r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "service" in body


def test_master_rejects_unknown_extension() -> None:
    with TestClient(app) as client:
        r = client.post(
            "/api/master",
            files={"file": ("malware.exe", io.BytesIO(b"abc"), "application/octet-stream")},
        )
    assert r.status_code == 400
    assert "detail" in r.json()


def test_status_not_found() -> None:
    with TestClient(app) as client:
        r = client.get("/api/status/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404


def test_content_length_too_large() -> None:
    with TestClient(app) as client:
        r = client.post(
            "/api/master",
            files={"file": ("test.wav", io.BytesIO(b"x"), "audio/wav")},
            headers={"Content-Length": str(100_000_000)},
        )
    assert r.status_code == 413
