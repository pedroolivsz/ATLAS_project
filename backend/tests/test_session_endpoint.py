import pytest
from fastapi.testclient import TestClient

from app.ai.providers.base import LLMProvider, ProviderResponse
from app.api.deps import get_repository
from app.api.routes.chat import get_provider
from app.api.deps import get_history_limit
from app.main import app

class FakeProvider(LLMProvider):
    @property
    def name(self):
        return "fake"

    async def chat(self, messages):
        return ProviderResponse(content="Olá, senhor.", provider="fake", model="m")

@pytest.fixture
def client(repo):
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_provider] = lambda: FakeProvider()
    yield TestClient(app)
    app.dependency_overrides.clear()
    app.dependency_overrides[get_history_limit] = lambda: 10

def test_listar_e_recuperar(client):
    assert client.get("/sessions").json() == []
    sid = client.post("/chat", json={"message": "oi"}).json()["session_id"]
    assert [s["id"] for s in client.get("/sessions").json()] == [sid]
    detail = client.get(f"/sessions/{sid}").json()
    assert [m["content"] for m in detail["messages"]] == ["oi", "Olá, senhor."]

def test_sessao_inexistente_404(client):
    assert client.get("/sessions/xyz").status_code == 404