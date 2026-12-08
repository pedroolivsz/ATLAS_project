import sqlite3

import pytest

from app.core.database import MIGRATIONS, migrate
from app.memory.conversation import SessionNotFound

pytestmark = pytest.mark.anyio


async def test_sessao_nova_vem_vazia(repo):
    s = await repo.create_session()
    got, msgs = await repo.get(s.id)
    assert got.id == s.id and msgs == []


async def test_mensagens_em_ordem(repo):
    s = await repo.create_session()
    await repo.add_exchange(s.id, "oi", "olá")
    await repo.add_exchange(s.id, "tudo?", "sim")
    _, msgs = await repo.get(s.id)
    assert [(m.role, m.content) for m in msgs] == [
        ("user", "oi"), ("assistant", "olá"), ("user", "tudo?"), ("assistant", "sim"),
    ]

async def test_sessao_inexistente(repo):
    with pytest.raises(SessionNotFound):
        await repo.get("nao-existe")
    assert not await repo.session_exists("nao-existe")


async def test_listagem_pela_atividade_mais_recente(repo):
    a = await repo.create_session()
    b = await repo.create_session()
    assert [s.id for s in await repo.list_sessions()] == [b.id, a.id]
    await repo.add_exchange(a.id, "x", "y")
    assert [s.id for s in await repo.list_sessions()] == [a.id, b.id]


async def test_dados_sobrevivem_a_novo_repositorio(repo):
    s = await repo.create_session()
    await repo.add_exchange(s.id, "oi", "olá")
    from app.memory.conversation import ConversationRepository
    _, msgs = await ConversationRepository(repo._db_path).get(s.id)
    assert len(msgs) == 2


async def test_migracao_idempotente(tmp_path):
    path = tmp_path / "m.db"
    migrate(path)
    migrate(path)
    conn = sqlite3.connect(path)
    try:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)
    finally:
        conn.close()

async def test_ultimas_n_mensagens_em_ordem(repo):
    s = await repo.create_session()
    for i in range(3):
        await repo.add_exchange(s.id, f"u{i}", f"a{i}")
    msgs = await repo.recent_messages(s.id, 4)
    assert [m.content for m in msgs] == ["u1", "a1", "u2", "a2"]


async def test_limite_impar_comeca_em_mensagem_do_usuario(repo):
    s = await repo.create_session()
    for i in range(3):
        await repo.add_exchange(s.id, f"u{i}", f"a{i}")
    msgs = await repo.recent_messages(s.id, 3)
    assert [m.content for m in msgs] == ["u2", "a2"]


async def test_limite_zero_e_sessao_nova(repo):
    s = await repo.create_session()
    assert await repo.recent_messages(s.id, 10) == []
    await repo.add_exchange(s.id, "oi", "olá")
    assert await repo.recent_messages(s.id, 0) == []

async def test_historico_ignora_mensagens_nao_publicas(repo):
    s = await repo.create_session()
    await repo.add_exchange(s.id, "u0", "a0")
    await repo.add_exchange(s.id, "[x]", "recusa", "sensitive")
    await repo.add_exchange(s.id, "u1", "a1")
    msgs = await repo.recent_messages(s.id, 10)
    assert [m.content for m in msgs] == ["u0", "a0", "u1", "a1"]