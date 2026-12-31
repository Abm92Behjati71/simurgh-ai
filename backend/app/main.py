from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from .providers import (
    ProviderNotConfigured,
    ProviderRequestError,
    build_provider,
)


class Settings(BaseSettings):
    provider: str = "mock"
    api_key: str = ""
    model: str = ""
    base_url: str = "https://api.openai.com/v1"
    model_config = SettingsConfigDict(
        env_prefix="SIMURGH_", env_file=".env", extra="ignore"
    )


settings = Settings()
app = FastAPI(
    title="SIMURGH AI API",
    description="An extensible, provider-neutral AI platform foundation.",
    version="0.2.0",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)


class ChatResponse(BaseModel):
    response: str
    provider: str
    model: str


@app.get("/health")
async def health():
    return {"status": "ok", "service": "simurgh-ai", "version": "0.2.0"}


@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        provider = build_provider(
            settings.provider,
            settings.api_key,
            settings.model,
            settings.base_url,
        )
        result = await provider.complete(request.message)
        return ChatResponse(
            response=result.text, provider=result.provider, model=result.model
        )
    except ProviderNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ProviderRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


# Serve the PWA shell from the same origin when the frontend directory is present.
frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
if frontend_dir.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
