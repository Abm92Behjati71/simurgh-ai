import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app, settings
from app.providers import (
    OpenAICompatibleProvider,
    ProviderNotConfigured,
    ProviderRequestError,
)

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_mock_chat(monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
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


@pytest.mark.asyncio
async def test_openai_compatible_provider_sends_chat_request():
    def handler(request):
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-secret"
        assert request.read()
        return httpx.Response(
            200,
            json={
                "model": "sample-model",
                "choices": [{"message": {"content": "Hello from model"}}],
            },
        )

    provider = OpenAICompatibleProvider(
        "test-secret",
        "sample-model",
        "https://provider.example/v1",
        transport=httpx.MockTransport(handler),
    )
    result = await provider.complete("Hi")
    assert result.text == "Hello from model"
    assert result.provider == "openai-compatible"
    assert result.model == "sample-model"


def test_openai_compatible_provider_requires_credentials():
    with pytest.raises(ProviderNotConfigured):
        OpenAICompatibleProvider("", "sample-model")


@pytest.mark.asyncio
async def test_provider_errors_are_sanitized():
    def handler(request):
        return httpx.Response(401, json={"error": "secret provider detail"})

    provider = OpenAICompatibleProvider(
        "test-secret",
        "sample-model",
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(ProviderRequestError) as error:
        await provider.complete("Hi")
    assert "secret provider detail" not in str(error.value)
