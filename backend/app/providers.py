"""Provider boundary and OpenAI-compatible chat adapter."""
from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx


@dataclass
class ChatResult:
    text: str
    provider: str
    model: str


class ProviderNotConfigured(RuntimeError):
    pass


class ProviderRequestError(RuntimeError):
    pass


class ChatProvider(ABC):
    @abstractmethod
    async def complete(self, prompt: str) -> ChatResult:
        raise NotImplementedError


class MockProvider(ChatProvider):
    """Safe local provider for development; it does not call an external model."""

    async def complete(self, prompt: str) -> ChatResult:
        return ChatResult(
            text=f"SIMURGH development response: {prompt}",
            provider="mock",
            model="echo-v1",
        )


class OpenAICompatibleProvider(ChatProvider):
    """Adapter for APIs implementing POST /chat/completions."""

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://api.openai.com/v1",
        timeout: float = 45.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if not api_key.strip():
            raise ProviderNotConfigured("SIMURGH_API_KEY is required for this provider.")
        if not model.strip():
            raise ProviderNotConfigured("SIMURGH_MODEL is required for this provider.")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport

    async def complete(self, prompt: str) -> ChatResult:
        url = f"{self.base_url}/chat/completions"
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout, transport=self.transport
            ) as client:
                response = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                response.raise_for_status()
                payload = response.json()
                text = payload["choices"][0]["message"]["content"]
                if not isinstance(text, str) or not text.strip():
                    raise ValueError("Empty or invalid model response")
                return ChatResult(
                    text=text,
                    provider="openai-compatible",
                    model=payload.get("model", self.model),
                )
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            # Do not expose provider response bodies, credentials, or request details.
            raise ProviderRequestError("The configured model provider request failed.") from exc


def build_provider(
    name: str,
    api_key: str = "",
    model: str = "",
    base_url: str = "https://api.openai.com/v1",
) -> ChatProvider:
    if name == "mock":
        return MockProvider()
    if name == "openai-compatible":
        return OpenAICompatibleProvider(api_key, model, base_url)
    # Do not silently fall back or transmit prompts to an unexpected service.
    raise ProviderNotConfigured(
        f"Provider '{name}' is not implemented/configured. Use 'mock' or 'openai-compatible'."
    )
