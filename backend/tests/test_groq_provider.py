import httpx
import pytest

from app.ai.providers.base import ChatMessage, ProviderError
from app.ai.providers.cloud.groq import GroqProvider

pytestmark = pytest.mark.anyio
MESSAGES = [ChatMessage('user', 'oi')]

@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.fixture
def provider():
    return GroqProvider("chave-falsa", "modelo-teste")

def mock_post(monkeypatch, *, response=None, error=None, captured=None):
    async def fake_post(self, url, **kwargs):
        if captured is not None:
            captured.update(url=url, **kwargs)
        if error:
            raise error
        return response

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

def ok_body(content="Olá!"):
    return {
        "model": "modelo-teste",
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 7},
    }

async def test_sucesso(monkeypatch, provider):
    mock_post(monkeypatch, response=httpx.Response(200, json=ok_body()))
    r = await provider.chat(MESSAGES)
    assert (r.content, r.provider, r.model) == ("Olá!", "groq", "modelo-teste")
    assert (r.prompt_tokens, r.completion_tokens) == (5, 7)

async def test_payload_e_autorizacao(monkeypatch, provider):
    captured = {}
    mock_post(monkeypatch, response=httpx.Response(200, json=ok_body()), captured=captured)
    await provider.chat(MESSAGES)
    assert captured["json"] == {
        "model": "modelo-teste",
        "messages": [{"role": "user", "content": "oi"}],
    }
    assert captured["headers"]["Authorization"] == "Bearer chave-falsa"

async def test_conteudo_nulo_vira_string_vazia(monkeypatch, provider):
    mock_post(monkeypatch, response=httpx.Response(200, json=ok_body(content=None)))
    assert (await provider.chat(MESSAGES)).content == ""

async def test_sem_usage_deixa_tokens_nulos(monkeypatch, provider):
    body = ok_body()
    del body["usage"]
    mock_post(monkeypatch, response=httpx.Response(200, json=body))
    r = await provider.chat(MESSAGES)
    assert r.prompt_tokens is None and r.completion_tokens is None

@pytest.mark.parametrize("status", [401, 429])
async def test_erro_http_com_mensagem(monkeypatch, provider, status):
    resp = httpx.Response(status, json={"error": {"message": "falhou"}})
    mock_post(monkeypatch, response=resp)
    with pytest.raises(ProviderError) as exc:
        await provider.chat(MESSAGES)
    assert exc.value.status_code == status
    assert exc.value.message == "falhou"
    assert exc.value.provider == "groq"

async def test_erro_http_sem_json(monkeypatch, provider):
    mock_post(monkeypatch, response=httpx.Response(500, text="<html>"))
    with pytest.raises(ProviderError) as exc:
        await provider.chat(MESSAGES)
    assert exc.value.message == "HTTP 500"
    assert exc.value.status_code == 500

async def test_timeout(monkeypatch, provider):
    mock_post(monkeypatch, error=httpx.ReadTimeout("lento"))
    with pytest.raises(ProviderError, match="timeout"):
        await provider.chat(MESSAGES)

async def test_erro_de_rede(monkeypatch, provider):
    mock_post(monkeypatch, error=httpx.ConnectError("sem rede"))
    with pytest.raises(ProviderError, match="erro de rede"):
        await provider.chat(MESSAGES)


@pytest.mark.parametrize("body", [{}, {"choices": []}, {"choices": [{}]}])
async def test_resposta_malformada(monkeypatch, provider, body):
    mock_post(monkeypatch, response=httpx.Response(200, json=body))
    with pytest.raises(ProviderError, match="formato inesperado"):
        await provider.chat(MESSAGES)

async def test_corpo_200_nao_json(monkeypatch, provider):
    mock_post(monkeypatch, response=httpx.Response(200, text="não é json"))
    with pytest.raises(ProviderError, match="formato inesperado"):
        await provider.chat(MESSAGES)

async def test_kind_do_erro(monkeypatch, provider):
    cases = [
        ({"error": httpx.ReadTimeout("x")}, "timeout"),
        ({"error": httpx.ConnectError("x")}, "network"),
        ({"response": httpx.Response(500, text="x")}, "http"),
        ({"response": httpx.Response(200, text="x")}, "format"),
    ]
    for kwargs, kind in cases:
        mock_post(monkeypatch, **kwargs)
        with pytest.raises(ProviderError) as exc:
            await provider.chat(MESSAGES)
        assert exc.value.kind == kind