"""Chat avec le tuteur (RAG) et historique des conversations."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.llm.base import LLMProvider
from app.ai.rag.embeddings import EmbeddingProvider
from app.ai.rag.vector_store import QdrantVectorStore
from app.api.deps import get_current_user, get_db, get_embedder, get_llm, get_store
from app.models import User
from app.schemas.chat import ChatRequest, ChatResponse, ConversationDetail, ConversationSummary
from app.services.chat_service import get_conversation_detail, list_conversations, send_message

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user),
         store: QdrantVectorStore = Depends(get_store), embedder: EmbeddingProvider = Depends(get_embedder),
         llm: LLMProvider = Depends(get_llm)) -> ChatResponse:
    """Pose une question au tuteur. Sans `conversation_id`, une nouvelle conversation est créée."""
    return send_message(db, user, request, store, embedder, llm)


@router.get("/history", response_model=list[ConversationSummary])
def history(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[ConversationSummary]:
    return list_conversations(db, user.id)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def conversation(conversation_id: uuid.UUID, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)) -> ConversationDetail:
    return get_conversation_detail(db, conversation_id, user.id)
