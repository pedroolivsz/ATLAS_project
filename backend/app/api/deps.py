from app.core.config import get_settings
from app.memory.conversation import ConversationRepository

def get_repository() -> ConversationRepository:
    return ConversationRepository(get_settings().db_path)

def get_history_limit() -> int:
    return get_settings().history_messages