from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
import logging, time

from app.ai.prompts import SYSTEM_PROMPT
from app.ai.providers.base import ChatMessage, LLMProvider, ProviderError
from app.ai.providers.cloud.groq import GroqProvider
from app.core.config import get_settings
from app.api.deps import get_repository
from app.api.deps import get_history_limit
from app.memory.conversation import ConversationRepository
from app.core.logging import kv

router = APIRouter()
log = logging.getLogger("atlas.chat")

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None

class ChatReply(BaseModel):
    reply: str
    provider: str
    model: str
    session_id: str

def _ms(t0):
     return round((time.perf_counter() - t0) * 1000)

def get_provider() -> LLMProvider:
    s = get_settings()
    return GroqProvider(
        s.groq_api_key.get_secret_value(),
        s.groq_model,
        max_tokens=s.groq_max_completion_tokens,
        reasoning_effort=s.groq_reasoning_effort,
    )

@router.post("/chat", response_model=ChatReply)
async def chat(
        body: ChatRequest, 
        provider: LLMProvider = Depends(get_provider),
        repository: ConversationRepository = Depends(get_repository),
        history_limit: int = Depends(get_history_limit),
    ):
        history: list[ChatMessage] = []

        if body.session_id:
             if not await repository.session_exists(body.session_id):
                  raise HTTPException(status_code=404, detail="Sessão não encontrada")

             stored = await repository.recent_messages(body.session_id, history_limit)
             history = [ChatMessage(message.role, message.content) for message in stored]

        messages = [ChatMessage("system", SYSTEM_PROMPT), *history, ChatMessage("user", body.message)]

        started = time.perf_counter()

        try:
            response = await provider.chat(messages)

        except ProviderError as e:
            log.warning(kv(event="provider_call", status="error", provider=e.provider, kind=e.kind,
                            http_status=e.status_code, latency_ms=_ms(started), session_id=body.session_id))
            raise HTTPException(status_code=502, detail=f"Falha no provedor ({e.provider})") from e

        latency = _ms(started)
        session_id = body.session_id or (await repository.create_session()).id
        await repository.add_exchange(session_id, body.message, response.content)
        log.info(kv(event="provider_call", status="ok", provider=response.provider, model=response.model,
                latency_ms=latency, prompt_tokens=response.prompt_tokens,
                completion_tokens=response.completion_tokens, session_id=session_id))
        
        return ChatReply(reply=response.content, provider=response.provider, model=response.model, session_id=session_id)