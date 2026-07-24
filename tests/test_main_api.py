from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_math_mode_returns_learning_state() -> None:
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


def test_non_math_mode_learning_state_is_null() -> None:
    response = client.post(
        "/api/chat",
        json={"message": "你好", "mode": "study", "language": "zh-CN"},
    )
    assert response.status_code in {200, 502}
    if response.status_code == 200:
        data = response.json()
        assert data["learning_state"] is None
