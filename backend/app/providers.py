"""Provider boundary. Keep vendor-specific code behind this interface."""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ChatResult:
    text: str
    provider: str
    model: str


class ProviderNotConfigured(RuntimeError):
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


def build_provider(name: str, api_key: str = "", model: str = "") -> ChatProvider:
    if name == "mock":
        return MockProvider()
    # Do not silently fall back or transmit prompts to an unexpected service.
    raise ProviderNotConfigured(
        f"Provider '{name}' is not implemented/configured. Use 'mock' for local development."
    )
