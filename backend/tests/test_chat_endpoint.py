import pytest
from fastapi.testclient import TestClient
import logging

from app.ai.prompts import SYSTEM_PROMPT
from app.ai.providers.base import LLMProvider, ProviderError, ProviderResponse
from app.api.routes.chat import get_provider
from app.api.deps import get_repository
from app.api.deps import get_history_limit
from app.ai.policy_engine import REDACTED
from app.main import app


@pytest.fixture
def client(repo):
    app.dependency_overrides[get_repository] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()
    app.dependency_overrides[get_history_limit] = lambda: 10


class FakeProvider(LLMProvider):
    def __init__(self, error=None):
        self.error = error
        self.received = None

    @property
    def name(self):
        return "fake"

    async def chat(self, messages):
        self.received = messages
        if self.error:
            raise self.error
        return ProviderResponse(content="Olá, senhor.", provider="fake", model="m")

def use(provider):
    app.dependency_overrides[get_provider] = lambda: provider

def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}

PREFLIGHT = {
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "content-type",
}

def test_cors_permite_origem_do_frontend(client):
    r = client.options("/chat", headers={"Origin": "http://localhost:5173", **PREFLIGHT})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"

def test_cors_nao_libera_outras_origens(client):
    r = client.options("/chat", headers={"Origin": "http://outro.exemplo", **PREFLIGHT})
    assert "access-control-allow-origin" not in r.headers

def test_sucesso_e_mensagens_enviadas(client):
    fake = FakeProvider()
    use(fake)
    r = client.post("/chat", json={"message": "oi"})
    assert r.status_code == 200
    body = r.json()
    assert body.pop("session_id")
    assert body == {"reply": "Olá, senhor.", "provider": "fake", "model": "m",
                "category": "public", "blocked": False}
    assert fake.received[0].role == "system"
    assert fake.received[0].content == SYSTEM_PROMPT
    assert (fake.received[1].role, fake.received[1].content) == ("user", "oi")


def test_erro_do_provedor_vira_502_sem_vazar_detalhes(client):
    use(FakeProvider(error=ProviderError("fake", "Invalid API Key", 401)))
    r = client.post("/chat", json={"message": "oi"})
    assert r.status_code == 502
    assert r.json()["detail"] == "Falha no provedor (fake)"
    assert "Invalid API Key" not in r.text


@pytest.mark.parametrize("payload", [{}, {"message": ""}, {"message": "x" * 4001}])
def test_validacao_da_entrada(client, payload):
    fake = FakeProvider()
    use(fake)
    assert client.post("/chat", json=payload).status_code == 422
    assert fake.received is None


def test_limite_de_4000_caracteres_e_aceito(client):
    use(FakeProvider())
    assert client.post("/chat", json={"message": "x" * 4000}).status_code == 200

def test_persiste_e_reutiliza_sessao(client):
    use(FakeProvider())
    sid = client.post("/chat", json={"message": "oi"}).json()["session_id"]
    r = client.post("/chat", json={"message": "e agora?", "session_id": sid})
    assert r.json()["session_id"] == sid
    msgs = client.get(f"/sessions/{sid}").json()["messages"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant"]


def test_sessao_inexistente_nao_chama_provedor(client):
    fake = FakeProvider()
    use(fake)
    r = client.post("/chat", json={"message": "oi", "session_id": "nao-existe"})
    assert r.status_code == 404 and fake.received is None

def test_falha_do_provedor_nao_cria_sessao(client):
    use(FakeProvider(error=ProviderError("fake", "x", 500)))
    assert client.post("/chat", json={"message": "oi"}).status_code == 502
    assert client.get("/sessions").json() == []

def test_historico_enviado_ao_provedor(client):
    fake = FakeProvider()
    use(fake)
    sid = client.post("/chat", json={"message": "oi"}).json()["session_id"]
    client.post("/chat", json={"message": "e agora?", "session_id": sid})
    assert [(m.role, m.content) for m in fake.received[1:]] == [
        ("user", "oi"), ("assistant", "Olá, senhor."), ("user", "e agora?"),
    ]

def test_historico_respeita_o_limite(client):
    fake = FakeProvider()
    use(fake)
    app.dependency_overrides[get_history_limit] = lambda: 2
    sid = client.post("/chat", json={"message": "m0"}).json()["session_id"]
    client.post("/chat", json={"message": "m1", "session_id": sid})
    client.post("/chat", json={"message": "m2", "session_id": sid})
    assert [m.content for m in fake.received[1:]] == ["m1", "Olá, senhor.", "m2"]

def test_log_de_sucesso_sem_conteudo(client, caplog):
    use(FakeProvider())
    with caplog.at_level(logging.INFO, logger="atlas"):
        client.post("/chat", json={"message": "segredo-123"})
    assert "status=ok" in caplog.text and "provider=fake" in caplog.text and "latency_ms=" in caplog.text
    assert "segredo-123" not in caplog.text and "Olá, senhor." not in caplog.text


def test_log_de_erro_sem_mensagem_bruta(client, caplog):
    use(FakeProvider(error=ProviderError("fake", "Invalid API Key sk-abc", 401, "http")))
    with caplog.at_level(logging.INFO, logger="atlas"):
        client.post("/chat", json={"message": "oi"})
    assert "status=error" in caplog.text and "kind=http" in caplog.text and "http_status=401" in caplog.text
    assert "Invalid API Key" not in caplog.text and "sk-abc" not in caplog.text

def test_sensivel_nao_chama_provedor_e_nao_grava_texto(client):
    fake = FakeProvider()
    use(fake)
    r = client.post("/chat", json={"message": "minha senha é hunter2"})
    body = r.json()
    assert r.status_code == 200 and body["blocked"] and body["category"] == "sensitive"
    assert fake.received is None
    msgs = client.get(f"/sessions/{body['session_id']}").json()["messages"]
    assert msgs[0]["content"] == REDACTED
    assert "hunter2" not in str(msgs)


def test_confidencial_bloqueado_mantem_texto_original(client):
    fake = FakeProvider()
    use(fake)
    r = client.post("/chat", json={"message": "assunto privado", "confidential": True})
    body = r.json()
    assert body["blocked"] and body["category"] == "confidential" and fake.received is None
    msgs = client.get(f"/sessions/{body['session_id']}").json()["messages"]
    assert msgs[0]["content"] == "assunto privado"


def test_trocas_bloqueadas_ficam_fora_do_historico(client):
    fake = FakeProvider()
    use(fake)
    sid = client.post("/chat", json={"message": "oi"}).json()["session_id"]
    client.post("/chat", json={"message": "senha: x", "session_id": sid})
    client.post("/chat", json={"message": "e agora?", "session_id": sid})
    assert [m.content for m in fake.received[1:]] == ["oi", "Olá, senhor.", "e agora?"]


def test_log_de_politica_sem_conteudo(client, caplog):
    use(FakeProvider())
    with caplog.at_level(logging.INFO, logger="atlas"):
        client.post("/chat", json={"message": "minha senha é hunter2"})
    assert "event=policy_decision" in caplog.text
    assert "category=sensitive" in caplog.text and "reason=senha" in caplog.text
    assert "hunter2" not in caplog.text