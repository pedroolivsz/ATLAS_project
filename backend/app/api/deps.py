from core.config import get_settings
from memory.conversation import ConversationRepository

def get_repository() -> ConversationRepository:
    return ConversationRepository(get_settings().db_path)