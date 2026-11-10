import pytest

from app.core.database import migrate
from app.memory.conversation import ConversationRepository


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "atlas.db"
    migrate(path)
    return ConversationRepository(path)