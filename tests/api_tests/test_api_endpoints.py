"""End-to-end FastAPI endpoint tests for LowZAI."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.controllers.app_controller import AppController, get_controller
from backend.database.connection import DatabaseManager, get_db_manager
from backend.main import create_app


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    db = DatabaseManager(sqlite_path=tmp_path / "test_lowzai.db", use_mysql=False)
    controller = AppController(db=db)
    app = create_app()

    app.dependency_overrides[get_db_manager] = lambda: db
    app.dependency_overrides[get_controller] = lambda: controller
    return TestClient(app)


def test_health_and_category_endpoints(client: TestClient):
    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["indexed_documents"] >= 20

    traffic_cats = client.get("/api/v1/traffic/categories")
    assert traffic_cats.status_code == 200
    assert len(traffic_cats.json()) == 14

    law_cats = client.get("/api/v1/laws/categories")
    assert law_cats.status_code == 200
    assert len(law_cats.json()) == 20


def test_auth_chat_and_history_flow(client: TestClient):
    signup = client.post(
        "/api/v1/auth/signup",
        json={
            "full_name": "Aarav Sharma",
            "email": "aarav@example.in",
            "password": "securepassword123",
            "preferred_language": "en",
        },
    )
    assert signup.status_code == 200
    token = signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "aarav@example.in"

    chat = client.post(
        "/api/v1/chat/ask",
        headers=headers,
        json={"query": "What is the fine for black film on car windows?"},
    )
    assert chat.status_code == 200
    chat_data = chat.json()
    assert chat_data["grounded"] is True
    assert any("CMVR Rule 100" in p for p in chat_data["relevant_provisions"])

    history = client.get("/api/v1/chat/history", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["query_text"] == "What is the fine for black film on car windows?"


def test_traffic_and_law_filters(client: TestClient):
    traffic = client.get("/api/v1/traffic/laws", params={"vehicle_type": "Two-Wheeler"})
    assert traffic.status_code == 200
    assert any("194D" in item["section"] for item in traffic.json())

    search = client.get("/api/v1/laws/search", params={"q": "Zero FIR"})
    assert search.status_code == 200
    assert any("Section 173" in item["section"] for item in search.json())
