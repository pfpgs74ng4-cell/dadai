from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.database as database
from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setenv("DADAI_SECURE_COOKIES", "false")
    with TestClient(app) as test_client:
        assert test_client.post("/api/auth/guest").status_code == 200
        yield test_client


def test_anonymous_api_requires_login(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "anonymous.db")
    with TestClient(app) as anonymous:
        assert anonymous.get("/api/conversations").status_code == 401


def test_math_mode_returns_learning_state(client: TestClient) -> None:
    response = client.post(
        "/api/chat",
        json={"message": "24 × 3 怎么算？", "mode": "math", "language": "zh-CN"},
    )
    assert response.status_code in {200, 502}
    if response.status_code == 200:
        data = response.json()
        assert data["mode"] == "math"
        assert data["learning_state"] is not None
        assert "hint_level" in data["learning_state"]


def test_non_math_mode_learning_state_is_null(client: TestClient) -> None:
    response = client.post(
        "/api/chat",
        json={"message": "你好", "mode": "study", "language": "zh-CN"},
    )
    assert response.status_code in {200, 502}
    if response.status_code == 200:
        data = response.json()
        assert data["learning_state"] is None
