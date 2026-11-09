from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_repository
from app.memory.conversation import ConversationRepository, SessionNotFound

router = APIRouter(prefix="/sessions")

class SessionOut(BaseModel):
    id: str
    created_at: str
    updated_at: str

class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: str

class SessionDetail(SessionOut):
    messages: list[MessageOut]

@router.post("", response_model=SessionOut, status_code=201)
async def create_sessions(repository: ConversationRepository = Depends(get_repository)):
    return asdict(await repository.create_session())

@router.get("", response_model=list[SessionOut])
async def list_sessions(repository: ConversationRepository = Depends(get_repository)):
    return [asdict(s) for s in await repository.list_sessions()]

@router.get("/{session_id}", response_model=SessionDetail)
async def get_session(session_id: str, repository: ConversationRepository = Depends(get_repository)):
    try:
        session, messages = await repository.get(session_id)
    except SessionNotFound:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    return {**asdict(session), "messages": [asdict(m) for m in messages]}