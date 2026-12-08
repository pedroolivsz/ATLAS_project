import httpx

from app.ai.providers.base import ChatMessage, LLMProvider, ProviderError, ProviderResponse


class OpenAICompatibleProvider(LLMProvider):
    _name: str
    _url: str
    _max_tokens_field = "max_tokens"

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
    ):
        self._api_key = api_key
        self._model = model
        self._timeout = httpx.Timeout(timeout, connect=10.0)
        self._max_tokens = max_tokens
        self._reasoning_effort = reasoning_effort

    @property
    def name(self) -> str:
        return self._name

    async def chat(self, messages: list[ChatMessage]) -> ProviderResponse:
        payload: dict = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        if self._max_tokens is not None:
            payload[self._max_tokens_field] = self._max_tokens
        if self._reasoning_effort is not None:
            payload["reasoning_effort"] = self._reasoning_effort
        headers = {"Authorization": f"Bearer {self._api_key}"}

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(self._url, json=payload, headers=headers)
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