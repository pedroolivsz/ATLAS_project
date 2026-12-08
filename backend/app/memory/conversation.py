import asyncio
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from sqlite3 import Connection
from uuid import uuid4

from app.core.database import connect

class SessionNotFound(Exception):
    pass

@dataclass(frozen=True, slots=True)
class Session:
    id: str
    created_at: str
    updated_at: str

@dataclass(frozen=True, slots=True)
class StoredMessage:
    id: int
    role: str
    content: str
    created_at: str

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")

class ConversationRepository:
    def __init__(self, db_path: Path):
        self._db_path = db_path

    def _exec(self, fn, *args):
        with closing(connect(self._db_path)) as conn, conn:
            return fn(conn, *args)

    async def _run(self, fn, *args):
        return await asyncio.to_thread(self._exec, fn, *args)

    async def create_session(self) -> Session:
        return await self._run(self._create_session)

    async def list_sessions(self) -> list[Session]:
        return await self._run(self._list_sessions)

    async def session_exists(self, session_id: str) -> bool:
        return await self._run(self._session_exists, session_id)

    async def get(self, session_id: str) -> tuple[Session, list[StoredMessage]]:
        return await self._run(self._get, session_id)

    async def add_exchange(
        self, session_id: str, user: str, assistant: str, category: str = "public"
    ) -> None:
        await self._run(self._add_exchange, session_id, user, assistant, category)

    async def recent_messages(self, session_id: str, limit: int) -> list[StoredMessage]:
        return await self._run(self._recent_messages, session_id, limit)

    @staticmethod
    def _create_session(conn: Connection) -> Session:
        now, sid = _now(), uuid4().hex
        conn.execute("INSERT INTO sessions VALUES (?, ?, ?)", (sid, now, now))
        return Session(sid, now, now)

    @staticmethod
    def _list_sessions(conn: Connection) -> list[Session]:
        rows = conn.execute("SELECT * FROM sessions ORDER BY updated_at DESC").fetchall()
        return [Session(**dict(r)) for r in rows]

    @staticmethod
    def _session_exists(conn: Connection, session_id: str) -> bool:
        return conn.execute("SELECT 1 FROM sessions WHERE id = ?", (session_id,)).fetchone() is not None

    @staticmethod
    def _get(conn: Connection, session_id: str):
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise SessionNotFound(session_id)
        msgs = conn.execute(
            "SELECT id, role, content, created_at FROM messages WHERE session_id = ? ORDER BY id",
            (session_id,),
        ).fetchall()
        return Session(**dict(row)), [StoredMessage(**dict(m)) for m in msgs]

    @staticmethod
    def _add_exchange(
        conn: Connection, session_id: str, user: str, assistant: str, category: str
    ) -> None:
        now = _now()
        conn.executemany(
            "INSERT INTO messages (session_id, role, content, created_at, category) "
            "VALUES (?, ?, ?, ?, ?)",
            [
                (session_id, "user", user, now, category),
                (session_id, "assistant", assistant, now, category),
            ],
        )
        conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))

    @staticmethod
    def _recent_messages(conn: Connection, session_id: str, limit: int) -> list[StoredMessage]:
        rows = conn.execute(
            "SELECT id, role, content, created_at FROM ("
            "SELECT id, role, content, created_at FROM messages "
            "WHERE session_id = ? AND category = 'public' ORDER BY id DESC LIMIT ?) ORDER BY id",
            (session_id, limit),
        ).fetchall()

        msgs = [StoredMessage(**dict(response)) for response in rows]

        if msgs and msgs[0].role == "assistant":
            msgs = msgs[1:]

        return msgs