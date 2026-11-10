from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.ai.prompts import SYSTEM_PROMPT
from app.ai.providers.base import ChatMessage, LLMProvider, ProviderError
from app.ai.providers.cloud.groq import GroqProvider
from app.core.config import get_settings
from app.api.deps import get_repository
from app.memory.conversation import ConversationRepository

router = APIRouter()

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None

class ChatReply(BaseModel):
    reply: str
    provider: str
    model: str
    session_id: str

def get_provider() -> LLMProvider:
    s = get_settings()
    return GroqProvider(s.groq_api_key.get_secret_value(), s.groq_model)

@router.post("/chat", response_model=ChatReply)
async def chat(
        body: ChatRequest, 
        provider: LLMProvider = Depends(get_provider),
        repository: ConversationRepository = Depends(get_repository),
    ):
        if body.session_id and not await repository.session_exists(body.session_id):
             raise HTTPException(status_code=404, detail="Sessão não encontrada")
        
        messages = [ChatMessage("system", SYSTEM_PROMPT), ChatMessage("user", body.message)]

        try:
            response = await provider.chat(messages)
        except ProviderError as e:
            raise HTTPException(status_code=502, detail=f"Falha no provedor ({e.provider})") from e

        session_id = body.session_id or (await repository.create_session()).id
        await repository.add_exchange(session_id, body.message, response.content)
        
        return ChatReply(reply=response.content, provider=response.provider, model=response.model, session_id=session_id)