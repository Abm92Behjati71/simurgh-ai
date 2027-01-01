"""Provider boundary and OpenAI-compatible text/vision adapter."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator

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

    async def complete_with_images(self, prompt: str, images: list[tuple[str, str]]) -> ChatResult:
        raise ProviderNotConfigured("The configured provider does not support image input.")

    async def stream(self, prompt: str) -> AsyncIterator[str]:
        """Compatibility fallback for providers without native streaming."""
        result = await self.complete(prompt)
        yield result.text


class MockProvider(ChatProvider):
    """Safe local provider for development; it does not call an external model."""

    async def complete(self, prompt: str) -> ChatResult:
        return ChatResult(
            text=f"SIMURGH development response: {prompt}",
            provider="mock",
            model="echo-v1",
        )

    async def complete_with_images(self, prompt: str, images: list[tuple[str, str]]) -> ChatResult:
        return ChatResult(
            text="Image input received, but image analysis is unavailable in mock mode. Configure a vision-capable model provider.",
            provider="mock",
            model="echo-v1",
        )

    async def stream(self, prompt: str) -> AsyncIterator[str]:
        text = f"SIMURGH development response: {prompt}"
        for start in range(0, len(text), 48):
            yield text[start:start + 48]


class OpenAICompatibleProvider(ChatProvider):
    """Adapter for APIs implementing POST /chat/completions with image_url support."""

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
        return await self._send([{"role": "user", "content": prompt}])

    async def complete_with_images(self, prompt: str, images: list[tuple[str, str]]) -> ChatResult:
        content = [{"type": "text", "text": prompt}]
        content.extend(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime_type};base64,{encoded}"},
            }
            for mime_type, encoded in images
        )
        return await self._send([{"role": "user", "content": content}])

    async def stream(self, prompt: str) -> AsyncIterator[str]:
        """Yield text deltas from an OpenAI-compatible SSE chat completion."""
        url = f"{self.base_url}/chat/completions"
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
                async with client.stream(
                    "POST",
                    url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": [{"role": "user", "content": prompt}],
                        "stream": True,
                    },
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if not data:
                            continue
                        if data == "[DONE]":
                            return
                        payload = __import__("json").loads(data)
                        choices = payload.get("choices") or []
                        if not choices:
                            continue
                        delta = choices[0].get("delta") or {}
                        text = delta.get("content")
                        if isinstance(text, str) and text:
                            yield text
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderRequestError("The configured model provider request failed.") from exc

    async def _send(self, messages: list[dict]) -> ChatResult:
        url = f"{self.base_url}/chat/completions"
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout, transport=self.transport
            ) as client:
                response = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={"model": self.model, "messages": messages},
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
