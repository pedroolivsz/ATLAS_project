from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

Role = Literal["system", "user", "assistant"]

@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: Role
    content: str

@dataclass(frozen=True, slots=True)
class ProviderResponse:
    content: str
    provider: str
    model: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None

class ProviderError(Exception):
    def __init__(self, provider: str, message: str, status_code: int | None = None, kind: str = "unknown"):
        super().__init__(f"[{provider}] {message}")
        self.provider = provider
        self.message = message
        self.status_code = status_code
        self.kind = kind

class LLMProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    async def chat(self, messages: list[ChatMessage]) -> ProviderResponse:
        """Envia as mensagens ao modelo. Levanta ProviderError em qualquer falha."""