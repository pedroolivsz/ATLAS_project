import pytest
from fastapi.testclient import TestClient

from app.ai.prompts import SYSTEM_PROMPT
from app.ai.providers.base import LLMProvider, ProviderError, ProviderResponse
from app.api.routes.chat import get_provider
from app.api.deps import get_repository
from app.main import app


@pytest.fixture
def client(repo):
    app.dependency_overrides[get_repository] = lambda: repo
    yield TestClient(app)
    app.dependency_overrides.clear()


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


def test_sucesso_e_mensagens_enviadas(client):
    fake = FakeProvider()
    use(fake)
    r = client.post("/chat", json={"message": "oi"})
    assert r.status_code == 200
    body = r.json()
    assert body.pop("session_id")
    assert body == {"reply": "Olá, senhor.", "provider": "fake", "model": "m"}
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