import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.agents.assistant import answer_assistant_query
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.audit import AuditResult
from app.models.auth import User
from app.models.bills import Bill
from app.models.consumer import Conversation, Message
from app.schemas.consumer import AssistantChatRequest, ConversationOut
from app.services.subscription_service import record_usage

router = APIRouter(prefix="/assistant", tags=["AI Tax & Consumer Assistant"])


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = list(
        db.scalars(
            select(Conversation).where(Conversation.user_id == user.id).order_by(desc(Conversation.updated_at))
        ).all()
    )
    return [ConversationOut.model_validate(r) for r in rows]


@router.get("/conversations/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.scalar(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user.id)
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return ConversationOut.model_validate(conv)


@router.post("/chat")
async def assistant_chat(
    payload: AssistantChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv: Conversation | None = None
    if payload.conversation_id:
        conv = db.scalar(
            select(Conversation).where(
                Conversation.id == payload.conversation_id,
                Conversation.user_id == user.id,
            )
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        conv = Conversation(
            user_id=user.id,
            bill_id=payload.bill_id,
            title=payload.message[:80],
            language=payload.language,
        )
        db.add(conv)
        db.flush()

    bill: Bill | None = None
    latest_audit: AuditResult | None = None
    target_bill_id = payload.bill_id or conv.bill_id
    if target_bill_id:
        bill = db.scalar(
            select(Bill).where(Bill.id == target_bill_id, Bill.user_id == user.id, Bill.deleted_at.is_(None))
        )
        if bill:
            latest_audit = db.scalar(
                select(AuditResult).where(AuditResult.bill_id == bill.id).order_by(desc(AuditResult.version))
            )

    db.add(Message(conversation_id=conv.id, role="user", content=payload.message))
    db.commit()

    allow_ai = bool(payload.allow_external_ai and user.ai_consent_given)
    reply = await answer_assistant_query(
        db=db,
        message=payload.message,
        language=payload.language,
        bill=bill,
        latest_audit=latest_audit,
        allow_external_ai=allow_ai,
    )

    msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=reply["content"],
        citations_json=reply["citations"],
        provider_used=reply["provider_used"],
        tokens_used=reply["tokens_used"],
    )
    db.add(msg)
    if reply["tokens_used"] > 0:
        record_usage(db, user.id, "ai_tokens", reply["tokens_used"], reference_id=conv.id)
    db.commit()
    db.refresh(msg)

    return {
        "conversation_id": conv.id,
        "message": {
            "id": msg.id,
            "role": msg.role,
            "content": msg.content,
            "citations_json": msg.citations_json,
            "provider_used": msg.provider_used,
            "tokens_used": msg.tokens_used,
            "created_at": msg.created_at.isoformat(),
        },
    }


@router.post("/chat/stream")
async def assistant_chat_stream(
    payload: AssistantChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = await assistant_chat(payload=payload, user=user, db=db)
    content = result["message"]["content"]

    async def _gen():
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': result['conversation_id'], 'citations': result['message']['citations_json'], 'provider_used': result['message']['provider_used']})}\n\n"
        # Chunk response cleanly for progressive rendering
        chunk_size = 48
        for i in range(0, len(content), chunk_size):
            yield f"data: {json.dumps({'type': 'delta', 'text': content[i:i+chunk_size]})}\n\n"
        yield f"data: {json.dumps({'type': 'done', 'message_id': result['message']['id']})}\n\n"

    return StreamingResponse(_gen(), media_type="text/event-stream")
