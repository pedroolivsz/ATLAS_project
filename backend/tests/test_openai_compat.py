import httpx
import pytest

from app.ai.providers.base import ChatMessage
from app.ai.providers.cloud.gemini import GeminiProvider
from app.ai.providers.cloud.groq import GroqProvider

pytestmark = pytest.mark.anyio
MESSAGES = [ChatMessage("user", "oi")]
BODY = {"model": "m", "choices": [{"message": {"content": "ok"}}]}


def capture(monkeypatch):
    captured = {}

    async def fake_post(self, url, **kwargs):
        captured.update(url=url, **kwargs)
        return httpx.Response(200, json=BODY)

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    return captured


async def test_groq_envia_parametros_de_geracao(monkeypatch):
    c = capture(monkeypatch)
    await GroqProvider("k", "m", max_tokens=2048, reasoning_effort="low").chat(MESSAGES)
    assert c["json"]["max_completion_tokens"] == 2048
    assert c["json"]["reasoning_effort"] == "low"
    assert "max_tokens" not in c["json"]


async def test_sem_parametros_payload_minimo(monkeypatch):
    c = capture(monkeypatch)
    await GroqProvider("k", "m").chat(MESSAGES)
    assert set(c["json"]) == {"model", "messages"}


async def test_gemini_url_nome_e_parametro(monkeypatch):
    c = capture(monkeypatch)
    r = await GeminiProvider("k", "m", max_tokens=100).chat(MESSAGES)
    assert c["url"].startswith("https://generativelanguage.googleapis.com/v1beta/openai/")
    assert c["json"]["max_tokens"] == 100
    assert r.provider == "gemini"

