import httpx

from app.ai.providers.base import ChatMessage, LLMProvider, ProviderError, ProviderResponse

_URL = "https://api.groq.com/openai/v1/chat/completions"

class GroqProvider(LLMProvider):
    def __init__(self, api_key: str, model: str, timeout: float = 60.0):
        self._api_key = api_key
        self._model = model
        self._timeout = httpx.Timeout(timeout, connect=10.0)

    @property
    def name(self) -> str:
        return "groq"

    async def chat(self, messages: list[ChatMessage]) -> ProviderResponse:
        payload = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        headers = {"Authorization": f"Bearer {self._api_key}"}

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(_URL, json=payload, headers=headers)
        except httpx.TimeoutException as e:
            raise ProviderError(self.name, "timeout na requisição", kind="timeout") from e
        except httpx.RequestError as e:
            raise ProviderError(self.name, f"erro de rede: {type(e).__name__}", kind="network") from e

        if resp.status_code != 200:
            raise ProviderError(self.name, self._error_message(resp), resp.status_code, kind="http")

        try:
            data = resp.json()
            content = data["choices"][0]["message"]["content"] or ""
            usage = data.get("usage") or {}
        except (ValueError, KeyError, IndexError, TypeError) as e:
            raise ProviderError(self.name, "Resposta em formato inesperado", kind="format") from e

        return ProviderResponse(
            content=content,
            provider=self.name,
            model=data.get("model", self._model),
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )
    @staticmethod
    def _error_message(resp: httpx.Response) -> str:
        try:
            return str(resp.json()["error"]["message"])
        except (ValueError, KeyError, TypeError):
            return f"HTTP {resp.status_code}"