"""Service de chat : conversations persistées + pipeline RAG.

À chaque message :
1. on retrouve (ou crée) la conversation de l'étudiant ;
2. on recharge l'historique récent pour que le tuteur comprenne le contexte ;
3. on appelle le RAG avec un LLM journalisé et soumis au quota (feature = chat) ;
4. on enregistre le message de l'étudiant et la réponse, avec les sources citées.
"""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.llm.base import ChatMessage, LLMProvider
from app.ai.rag.embeddings import EmbeddingProvider
from app.ai.rag.pipeline import MAX_HISTORY_MESSAGES, RAGPipeline
from app.ai.rag.vector_store import QdrantVectorStore
from app.models import Conversation, Message, Subject, User
from app.models.enums import LLMFeature, MessageRole
from app.schemas.chat import ChatRequest, ChatResponse, ConversationDetail, ConversationSummary, MessageRead
from app.services.llm_usage import TrackedLLM
from app.ai.nlp.intent import classify_intent
from app.services.progress_service import suggested_level


class ConversationNotFoundError(ValueError):
    pass


def _get_conversation(db: Session, conversation_id: uuid.UUID, user_id: uuid.UUID) -> Conversation:
    conv = db.get(Conversation, conversation_id)
    if conv is None or conv.user_id != user_id:
        raise ConversationNotFoundError("conversation introuvable")
    return conv


def send_message(db: Session, user: User, request: ChatRequest, store: QdrantVectorStore,
                 embedder: EmbeddingProvider, llm: LLMProvider) -> ChatResponse:
    if request.conversation_id:
        conv = _get_conversation(db, request.conversation_id, user.id)
    else:
        subject = db.scalar(select(Subject).where(Subject.slug == request.subject)) if request.subject else None
        title = request.message.strip().replace("\n", " ")
        conv = Conversation(user_id=user.id, subject_id=subject.id if subject else None,
                            title=title[:80] + ("…" if len(title) > 80 else ""))
        db.add(conv)
        db.flush()

    previous = db.scalars(
        select(Message).where(Message.conversation_id == conv.id)
        .order_by(Message.created_at.desc()).limit(MAX_HISTORY_MESSAGES)
    ).all()
    history = [ChatMessage(role=m.role.value, content=m.content) for m in reversed(previous)]

    # Niveau : celui choisi par l'étudiant, sinon déduit de sa maîtrise du chapitre / de la matière
    level = request.level or suggested_level(db, user.id, request.subject, request.chapter)
    # Intention du message (phase 14) : enregistrée, renvoyée à l'interface, et utilisée pour le mode de réponse
    detected = classify_intent(request.message)
    tracked = TrackedLLM(llm, db, LLMFeature.CHAT, user_id=user.id)
    result = RAGPipeline(store, embedder, tracked).answer(
        request.message, subject=request.subject, chapter=request.chapter, level=level, history=history,
        intent=detected.intent, intent_method=detected.method,
    )

    # Heures fixées par le code : now() de PostgreSQL renvoie l'heure de DÉBUT de transaction,
    # la question et la réponse auraient la même heure et leur ordre serait indéterminé.
    asked_at = datetime.now(UTC)
    db.add(Message(conversation_id=conv.id, role=MessageRole.USER, content=request.message,
                   intent=detected.intent, created_at=asked_at))
    answer_msg = Message(
        conversation_id=conv.id, role=MessageRole.ASSISTANT, content=result.answer,
        sources=[s.model_dump() for s in result.sources] or None,
        tokens_used=(result.prompt_tokens or 0) + (result.completion_tokens or 0),
        created_at=max(datetime.now(UTC), asked_at + timedelta(microseconds=1)),
    )
    db.add(answer_msg)
    conv.updated_at = datetime.now(UTC)
    db.commit()
    return ChatResponse(
        conversation_id=conv.id, message_id=answer_msg.id, answer=result.answer, grounded=result.grounded,
        sources=result.sources, citations_missing=result.citations_missing,
        latency_s=result.timings.get("total_s", 0.0), level_used=level,
        mode=result.mode, intent=detected.intent, intent_method=detected.method,
    )


def list_conversations(db: Session, user_id: uuid.UUID) -> list[ConversationSummary]:
    rows = db.execute(
        select(Conversation, func.count(Message.id))
        .outerjoin(Message, Message.conversation_id == Conversation.id)
        .where(Conversation.user_id == user_id)
        .group_by(Conversation.id)
        .order_by(Conversation.updated_at.desc())
    ).all()
    return [ConversationSummary(id=c.id, title=c.title, subject_id=c.subject_id, created_at=c.created_at,
                                updated_at=c.updated_at, message_count=n) for c, n in rows]


def get_conversation_detail(db: Session, conversation_id: uuid.UUID, user_id: uuid.UUID) -> ConversationDetail:
    conv = _get_conversation(db, conversation_id, user_id)
    messages = db.scalars(select(Message).where(Message.conversation_id == conv.id)
                          .order_by(Message.created_at)).all()
    return ConversationDetail(
        id=conv.id, title=conv.title, subject_id=conv.subject_id, created_at=conv.created_at,
        updated_at=conv.updated_at, message_count=len(messages),
        messages=[MessageRead(id=m.id, role=m.role.value, content=m.content, sources=m.sources,
                              created_at=m.created_at) for m in messages],
    )
