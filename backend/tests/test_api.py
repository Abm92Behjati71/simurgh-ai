from fastapi.testclient import TestClient

from app.main import app, settings

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_mock_chat():
    response = client.post("/api/v1/chat", json={"message": "hello"})
    assert response.status_code == 200
    assert response.json()["provider"] == "mock"
    assert "hello" in response.json()["response"]


def test_empty_message_is_rejected():
    response = client.post("/api/v1/chat", json={"message": ""})
    assert response.status_code == 422


def test_unconfigured_provider_returns_503(monkeypatch):
    monkeypatch.setattr(settings, "provider", "not-configured")
    response = client.post("/api/v1/chat", json={"message": "hello"})
    assert response.status_code == 503
    assert "not implemented/configured" in response.json()["detail"]


def test_frontend_is_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "SIMURGH AI" in response.text
