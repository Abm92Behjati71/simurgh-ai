import uuid
from io import BytesIO

import httpx
import pytest
from fastapi.testclient import TestClient
from docx import Document as DocxDocument
from openpyxl import Workbook
from PIL import Image

from app.main import app, settings
from app.database import Base, engine
from app.document_parser import DocumentParseError, extract_text
from app.plugin_registry import discover_plugins
from app.providers import OpenAICompatibleProvider, ProviderNotConfigured, ProviderRequestError


@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client


def register(client):
    email = f"{uuid.uuid4().hex}@example.com"
    response = client.post("/api/v1/auth/register", json={"email": email, "password": "correct-horse-42"})
    assert response.status_code == 201, response.text
    return email


def test_health_and_readiness(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["database"] == "ok"


def test_readiness_rejects_unconfigured_provider(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "not-configured")
    response = client.get("/ready")
    assert response.status_code == 503


def test_chat_requires_authentication(client):
    response = client.post("/api/v1/chat", json={"message": "hello"})
    assert response.status_code == 401


def test_register_login_and_logout(client):
    email = register(client)
    assert client.get("/api/v1/auth/me").json()["email"] == email
    client.post("/api/v1/auth/logout")
    assert client.get("/api/v1/auth/me").status_code == 401
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "correct-horse-42"})
    assert response.status_code == 200
    assert response.json()["email"] == email
    assert client.get("/api/v1/auth/me").status_code == 200


def test_duplicate_registration_is_rejected(client):
    email = register(client)
    response = client.post("/api/v1/auth/register", json={"email": email, "password": "correct-horse-42"})
    assert response.status_code == 409


def test_login_rejects_wrong_password(client):
    email = register(client)
    client.post("/api/v1/auth/logout")
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-password"})
    assert response.status_code == 401


def test_mock_chat_is_persisted_and_owned(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    response = client.post("/api/v1/chat", json={"message": "hello history"})
    assert response.status_code == 200
    data = response.json()
    assert data["provider"] == "mock"
    assert "hello history" in data["response"]
    conversation = client.get(f"/api/v1/conversations/{data['conversation_id']}")
    assert conversation.status_code == 200
    assert [item["role"] for item in conversation.json()["messages"]] == ["user", "assistant"]
    assert conversation.json()["messages"][0]["content"] == "hello history"


def test_conversation_isolation_and_delete(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    chat = client.post("/api/v1/chat", json={"message": "private"})
    conversation_id = chat.json()["conversation_id"]
    client.post("/api/v1/auth/logout")
    other_email = register(client)
    assert client.get(f"/api/v1/conversations/{conversation_id}").status_code == 404
    assert client.delete(f"/api/v1/conversations/{conversation_id}").status_code == 404
    assert client.get("/api/v1/conversations").json() == []
    assert other_email
    client.post("/api/v1/auth/logout")
    client.post("/api/v1/auth/login", json={"email": other_email, "password": "correct-horse-42"})
    assert client.get("/api/v1/auth/me").status_code == 200


def test_delete_conversation(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    data = client.post("/api/v1/chat", json={"message": "delete me"}).json()
    deleted = client.delete(f"/api/v1/conversations/{data['conversation_id']}")
    assert deleted.status_code == 200
    assert client.get(f"/api/v1/conversations/{data['conversation_id']}").status_code == 404


def test_empty_message_is_rejected(client):
    register(client)
    response = client.post("/api/v1/chat", json={"message": ""})
    assert response.status_code == 422


def test_unconfigured_provider_returns_503(client, monkeypatch):
    register(client)
    monkeypatch.setattr(settings, "provider", "not-configured")
    response = client.post("/api/v1/chat", json={"message": "hello"})
    assert response.status_code == 503
    assert "not implemented/configured" in response.json()["detail"]


def test_frontend_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "SIMURGH AI" in response.text
    assert "register-form" in response.text


@pytest.mark.asyncio
async def test_openai_compatible_provider_sends_chat_request():
    def handler(request):
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-secret"
        assert request.read()
        return httpx.Response(200, json={
            "model": "sample-model",
            "choices": [{"message": {"content": "Hello from model"}}],
        })

    provider = OpenAICompatibleProvider(
        "test-secret", "sample-model", "https://provider.example/v1",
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
        "test-secret", "sample-model",
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(ProviderRequestError) as error:
        await provider.complete("Hi")
    assert "secret provider detail" not in str(error.value)


def test_upload_and_read_text_document(client):
    register(client)
    response = client.post(
        "/api/v1/documents",
        files={"file": ("notes.txt", b"Simurgh document test content", "text/plain")},
    )
    assert response.status_code == 201, response.text
    document_id = response.json()["id"]
    details = client.get(f"/api/v1/documents/{document_id}")
    assert details.status_code == 200
    assert details.json()["extracted_text"] == "Simurgh document test content"
    assert client.get("/api/v1/documents").json()[0]["filename"] == "notes.txt"


def test_document_context_can_be_attached_to_chat(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    uploaded = client.post(
        "/api/v1/documents",
        files={"file": ("facts.txt", b"Key fact: the ancient city is Persepolis.", "text/plain")},
    )
    document_id = uploaded.json()["id"]
    response = client.post(
        "/api/v1/chat",
        json={"message": "Summarize this document", "document_ids": [document_id]},
    )
    assert response.status_code == 200
    assert "Key fact: the ancient city is Persepolis." in response.json()["response"]


def test_document_ownership_and_deletion(client):
    register(client)
    uploaded = client.post(
        "/api/v1/documents",
        files={"file": ("private.txt", b"private content", "text/plain")},
    )
    document_id = uploaded.json()["id"]
    client.post("/api/v1/auth/logout")
    register(client)
    assert client.get(f"/api/v1/documents/{document_id}").status_code == 404
    assert client.delete(f"/api/v1/documents/{document_id}").status_code == 404
    assert client.post(
        "/api/v1/chat",
        json={"message": "use another user's file", "document_ids": [document_id]},
    ).status_code == 404


def test_unsupported_document_is_rejected(client):
    register(client)
    response = client.post(
        "/api/v1/documents",
        files={"file": ("payload.exe", b"not allowed", "application/octet-stream")},
    )
    assert response.status_code == 422


def test_account_export_includes_user_data(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    email = register(client)
    client.post("/api/v1/chat", json={"message": "export this"})
    client.post(
        "/api/v1/documents",
        files={"file": ("export.txt", b"exported document", "text/plain")},
    )
    exported = client.get("/api/v1/account/export")
    assert exported.status_code == 200
    payload = exported.json()
    assert payload["account"]["email"] == email
    assert payload["conversations"][0]["messages"][0]["content"] == "export this"
    assert payload["documents"][0]["extracted_text"] == "exported document"


def test_account_deletion_requires_password_and_removes_data(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    client.post("/api/v1/chat", json={"message": "delete account data"})
    wrong = client.request("DELETE", "/api/v1/account", json={"password": "wrong"})
    assert wrong.status_code == 401
    deleted = client.request("DELETE", "/api/v1/account", json={"password": "correct-horse-42"})
    assert deleted.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401



def test_docx_and_xlsx_text_extraction():
    doc = DocxDocument()
    doc.add_paragraph("DOCX extraction works")
    docx_buffer = BytesIO()
    doc.save(docx_buffer)
    docx_text, docx_type = extract_text("sample.docx", docx_buffer.getvalue())
    assert "DOCX extraction works" in docx_text
    assert "wordprocessingml" in docx_type

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Data"
    sheet.append(["Name", "Value"])
    sheet.append(["Simurgh", 42])
    xlsx_buffer = BytesIO()
    workbook.save(xlsx_buffer)
    xlsx_text, xlsx_type = extract_text("sample.xlsx", xlsx_buffer.getvalue())
    assert "Simurgh | 42" in xlsx_text
    assert "spreadsheetml" in xlsx_type


def test_csv_extraction_and_invalid_pdf_rejection():
    csv_text, media_type = extract_text("table.csv", b"name,value\nalpha,10\nbeta,20")
    assert "alpha | 10" in csv_text
    assert media_type == "text/csv"
    with pytest.raises(DocumentParseError):
        extract_text("fake.pdf", b"not a pdf")


def test_plugin_directory_lists_validated_manifest_only():
    result = discover_plugins()
    assert len(result["plugins"]) >= 1
    plugin = next(item for item in result["plugins"] if item["id"] == "org.simurgh.hello")
    assert plugin["status"] == "manifest_only"
    assert plugin["executable"] is False


def test_plugin_manifest_rejects_unsafe_entrypoint(tmp_path):
    import json

    plugin_dir = tmp_path / "unsafe"
    plugin_dir.mkdir()
    manifest = {
        "schema_version": "1.0",
        "id": "org.example.unsafe",
        "name": "Unsafe",
        "version": "1.0.0",
        "description": "Invalid path test",
        "entrypoint": "../escape.py",
        "permissions": [],
        "capabilities": [],
        "runtime": {"type": "python", "minimum_version": "3.11"},
    }
    (plugin_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    result = discover_plugins(tmp_path)
    assert result["plugins"] == []
    assert result["rejected_manifests"] == ["unsafe"]



def test_followup_chat_receives_bounded_conversation_history(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    first = client.post("/api/v1/chat", json={"message": "My preferred city is Shiraz."}).json()
    second = client.post(
        "/api/v1/chat",
        json={
            "message": "Which city did I mention?",
            "conversation_id": first["conversation_id"],
        },
    )
    assert second.status_code == 200
    assert "My preferred city is Shiraz." in second.json()["response"]
    assert "Which city did I mention?" in second.json()["response"]



@pytest.mark.asyncio
async def test_openai_compatible_provider_sends_image_payload():
    import base64

    def handler(request):
        payload = request.read().decode("utf-8")
        assert '"type":"image_url"' in payload
        assert "data:image/png;base64,aGVsbG8=" in payload
        return httpx.Response(200, json={
            "model": "vision-model",
            "choices": [{"message": {"content": "Image described"}}],
        })

    provider = OpenAICompatibleProvider(
        "test-secret", "vision-model",
        transport=httpx.MockTransport(handler),
    )
    result = await provider.complete_with_images(
        "Describe this", [("image/png", base64.b64encode(b"hello").decode("ascii"))]
    )
    assert result.text == "Image described"


def test_image_chat_accepts_valid_png_in_mock_mode(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    buffer = BytesIO()
    Image.new("RGB", (4, 4), (30, 80, 120)).save(buffer, format="PNG")
    response = client.post(
        "/api/v1/chat/images",
        data={"message": "What is in this picture?"},
        files=[("images", ("sample.png", buffer.getvalue(), "image/png"))],
    )
    assert response.status_code == 200, response.text
    assert "unavailable in mock mode" in response.json()["response"]


def test_image_chat_rejects_invalid_image(client):
    register(client)
    response = client.post(
        "/api/v1/chat/images",
        data={"message": "Describe this"},
        files=[("images", ("fake.png", b"not an image", "image/png"))],
    )
    assert response.status_code == 422



def test_personal_memory_is_opt_in_and_user_controlled(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    assert client.get("/api/v1/settings").json()["memory_enabled"] is False
    saved = client.post(
        "/api/v1/memories",
        json={"content": "My preferred language is Persian."},
    )
    assert saved.status_code == 201
    memory_id = saved.json()["id"]

    disabled_chat = client.post("/api/v1/chat", json={"message": "Say hello"})
    assert "My preferred language is Persian." not in disabled_chat.json()["response"]

    enabled = client.patch("/api/v1/settings/memory", json={"enabled": True})
    assert enabled.json()["memory_enabled"] is True
    enabled_chat = client.post("/api/v1/chat", json={"message": "Say hello"})
    assert "My preferred language is Persian." in enabled_chat.json()["response"]

    exported = client.get("/api/v1/account/export").json()
    assert exported["memories"][0]["content"] == "My preferred language is Persian."
    deleted = client.delete(f"/api/v1/memories/{memory_id}")
    assert deleted.status_code == 200
    assert client.get("/api/v1/memories").json() == []


def test_memories_are_private_between_accounts(client):
    register(client)
    saved = client.post("/api/v1/memories", json={"content": "Private memory"}).json()
    client.post("/api/v1/auth/logout")
    register(client)
    assert client.get("/api/v1/memories").json() == []
    assert client.delete(f"/api/v1/memories/{saved['id']}").status_code == 404



def test_streaming_chat_returns_live_events_and_persists_completed_reply(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    response = client.post(
        "/api/v1/chat/stream",
        json={"message": "stream this answer"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert '"type": "delta"' in response.text
    assert '"type": "done"' in response.text
    assert "SIMURGH development response:" in response.text
    done_line = next(
        line[6:] for line in response.text.splitlines()
        if line.startswith("data: ") and '"type": "done"' in line
    )
    import json
    done = json.loads(done_line)
    conversation = client.get(f"/api/v1/conversations/{done['conversation_id']}")
    assert [item["role"] for item in conversation.json()["messages"]] == ["user", "assistant"]
    assert "stream this answer" in conversation.json()["messages"][0]["content"]


@pytest.mark.asyncio
async def test_openai_compatible_provider_parses_streaming_deltas():
    async def handler(request):
        assert request.url.path == "/v1/chat/completions"
        payload = __import__("json").loads(request.content)
        assert payload["stream"] is True
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=(
                b'data: {"choices":[{"delta":{"content":"Hello "}}]}\n\n'
                b'data: {"choices":[{"delta":{"content":"world"}}]}\n\n'
                b'data: [DONE]\n\n'
            ),
        )

    provider = OpenAICompatibleProvider(
        "test-secret", "sample-model",
        transport=httpx.MockTransport(handler),
    )
    chunks = [chunk async for chunk in provider.stream("Hi")]
    assert chunks == ["Hello ", "world"]



def test_cross_origin_mutations_are_rejected_but_same_origin_is_allowed(client, monkeypatch):
    monkeypatch.setattr(settings, "provider", "mock")
    register(client)
    blocked = client.post(
        "/api/v1/chat",
        json={"message": "cross origin"},
        headers={"Origin": "https://attacker.example"},
    )
    assert blocked.status_code == 403
    allowed = client.post(
        "/api/v1/chat",
        json={"message": "same origin"},
        headers={"Origin": "http://testserver"},
    )
    assert allowed.status_code == 200
