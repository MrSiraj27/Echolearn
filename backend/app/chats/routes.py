import json
import logging
import re
import threading
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.voice.clone_routes import pregenerate_clone
from app.chats.export import build_markdown, build_pdf
from app.chats.schemas import (
    ChatDetailResponse,
    ChatListItem,
    ChatResponse,
    CreateChatRequest,
    DiagramRequest,
    DiagramResponse,
    ExplainRequest,
    ExplainResponse,
    InfographicRequest,
    InfographicResponse,
    MessageFeedbackRequest,
    MessageFeedbackResponse,
    MessageResponse,
    SendMessageRequest,
    TranslationItem,
)
from app.core.database import get_db
from app.core.security import block_if_impersonating, get_current_user
from app.models import (
    Chat,
    ChatDocument,
    Document,
    DocumentStatus,
    Message,
    MessageFeedback,
    MessageRole,
    MessageTranslation,
    QueryLog,
    User,
    Workspace,
    WorkspaceDocument,
)
from app.admin.config_service import is_feature_enabled
from app.chats.translation_service import explain_with_cache
from app.core.languages import EXPLAIN_TARGETS, ExplainMode, Language
from fastapi.concurrency import run_in_threadpool
from app.core.usage import check_and_record_usage
from app.rag.diagram import generate_diagram
from app.rag.infographic_generator import VALID_TEMPLATES, extract_infographic_data
from app.rag.langgraph_pipeline import run_rag_pipeline, stream_rag_pipeline
from app.rag.smalltalk import detect_smalltalk_reply
from app.rag.vectorstore import search, search_multi_document

router = APIRouter(prefix="/chats", tags=["chats"])
logger = logging.getLogger(__name__)


def _preferred_explain_language(user: User) -> Language | None:
    """The user's auto-explain language, or None when it is English / unset / unknown."""
    try:
        language = Language(user.preferred_language or "en")
    except ValueError:
        return None
    return language if language in EXPLAIN_TARGETS else None


def _get_owned_chat(db: Session, chat_id: uuid.UUID, user_id: uuid.UUID) -> Chat:
    chat = db.query(Chat).filter(Chat.id == chat_id, Chat.user_id == user_id).first()
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found.")
    return chat


def _get_ready_document_ids(db: Session, chat: Chat) -> list[uuid.UUID]:
    """Documents this chat can search right now — resolved fresh on every call rather than
    frozen at chat-creation time, so a document that finishes embedding after the chat was
    created (or a document added to the chat's workspace later) becomes searchable
    automatically, with no need to start a new chat.
    """
    if chat.workspace_id:
        rows = (
            db.query(Document.id)
            .join(WorkspaceDocument, WorkspaceDocument.document_id == Document.id)
            .filter(
                WorkspaceDocument.workspace_id == chat.workspace_id,
                Document.status.in_([DocumentStatus.embedded, DocumentStatus.ready]),
            )
            .all()
        )
        return [row.id for row in rows]

    rows = (
        db.query(Document.id)
        .join(ChatDocument, ChatDocument.document_id == Document.id)
        .filter(
            ChatDocument.chat_id == chat.id,
            Document.status.in_([DocumentStatus.embedded, DocumentStatus.ready]),
        )
        .all()
    )
    return [row.id for row in rows]


def _derive_chat_title(filenames: list[str]) -> str | None:
    """Turn document filename(s) into a friendly chat title, e.g. 'style_guide-v2.pdf' ->
    'Style guide v2'. Falls back to None (frontend shows 'Untitled chat') if none given."""
    if not filenames:
        return None

    def clean(name: str) -> str:
        stem = name.rsplit(".", 1)[0]
        words = re.sub(r"[\s_\-]+", " ", stem).strip()
        return words[:1].upper() + words[1:] if words else stem

    cleaned = [clean(f) for f in filenames]
    if len(cleaned) == 1:
        return cleaned[0][:60]
    return f"{cleaned[0]} + {len(cleaned) - 1} more"[:60]


@router.post("/", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
def create_chat(
    payload: CreateChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.workspace_id:
        workspace = (
            db.query(Workspace)
            .filter(Workspace.id == payload.workspace_id, Workspace.user_id == current_user.id)
            .first()
        )
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found.")

        title = payload.title or workspace.name
        chat = Chat(user_id=current_user.id, title=title, workspace_id=workspace.id)
        db.add(chat)
        db.commit()
        db.refresh(chat)
        return chat

    documents: list[Document] = []
    if payload.document_ids:
        documents = (
            db.query(Document)
            .filter(Document.id.in_(payload.document_ids), Document.user_id == current_user.id)
            .all()
        )
        if len(documents) != len(set(payload.document_ids)):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="One or more documents not found.")

    title = payload.title or _derive_chat_title([d.filename for d in documents])
    chat = Chat(user_id=current_user.id, title=title)
    db.add(chat)
    db.flush()

    for document_id in payload.document_ids:
        db.add(ChatDocument(chat_id=chat.id, document_id=document_id))

    db.commit()
    db.refresh(chat)
    return chat


@router.get("/", response_model=list[ChatListItem])
def list_chats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The user's chats, most recently used first, each with its documents and last message,
    so the app can reopen the chat a student was in instead of starting a new one."""
    last_at = (
        db.query(Message.chat_id, func.max(Message.created_at).label("last_at"))
        .join(Chat, Chat.id == Message.chat_id)
        .filter(Chat.user_id == current_user.id)
        .group_by(Message.chat_id)
        .subquery()
    )
    rows = (
        db.query(Chat, last_at.c.last_at)
        .outerjoin(last_at, last_at.c.chat_id == Chat.id)
        .filter(Chat.user_id == current_user.id)
        .order_by(func.coalesce(last_at.c.last_at, Chat.created_at).desc())
        .all()
    )
    doc_rows = (
        db.query(ChatDocument.chat_id, ChatDocument.document_id)
        .join(Chat, Chat.id == ChatDocument.chat_id)
        .filter(Chat.user_id == current_user.id)
        .all()
    )
    docs_by_chat: dict[uuid.UUID, list[str]] = {}
    for chat_id, document_id in doc_rows:
        docs_by_chat.setdefault(chat_id, []).append(str(document_id))

    items = []
    for chat, last in rows:
        last_message = (
            db.query(Message)
            .filter(Message.chat_id == chat.id)
            .order_by(Message.created_at.desc())
            .first()
        )
        items.append(
            ChatListItem(
                id=chat.id,
                title=chat.title,
                created_at=chat.created_at,
                preview=(last_message.content[:120] if last_message else None),
                last_activity_at=last or chat.created_at,
                document_ids=sorted(docs_by_chat.get(chat.id, [])),
                workspace_id=chat.workspace_id,
            )
        )
    return items


@router.get("/{chat_id}", response_model=ChatDetailResponse)
def get_chat_detail(
    chat_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chat = _get_owned_chat(db, chat_id, current_user.id)

    if chat.workspace_id:
        document_ids = [
            row.document_id
            for row in db.query(WorkspaceDocument).filter(WorkspaceDocument.workspace_id == chat.workspace_id).all()
        ]
        workspace_name = chat.workspace.name if chat.workspace else None
    else:
        document_ids = [
            row.document_id for row in db.query(ChatDocument).filter(ChatDocument.chat_id == chat.id).all()
        ]
        workspace_name = None

    return ChatDetailResponse(
        id=chat.id,
        title=chat.title,
        created_at=chat.created_at,
        document_ids=document_ids,
        workspace_id=chat.workspace_id,
        workspace_name=workspace_name,
    )


@router.get("/{chat_id}/messages", response_model=list[MessageResponse])
def get_chat_messages(
    chat_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_owned_chat(db, chat_id, current_user.id)
    messages = (
        db.query(Message).filter(Message.chat_id == chat_id).order_by(Message.created_at.asc()).all()
    )

    # Attach any Urdu / Roman Urdu renderings already generated, in one query.
    translations_by_message: dict[uuid.UUID, list[TranslationItem]] = {}
    if messages:
        rows = (
            db.query(MessageTranslation)
            .filter(MessageTranslation.message_id.in_([m.id for m in messages]))
            .order_by(MessageTranslation.created_at.asc())
            .all()
        )
        for row in rows:
            translations_by_message.setdefault(row.message_id, []).append(
                TranslationItem(
                    language=row.language,
                    mode=row.mode,
                    text=row.text,
                    fidelity_warning=row.fidelity_warning,
                )
            )

    feedback_by_message: dict[uuid.UUID, str] = {}
    if messages:
        feedback_rows = (
            db.query(MessageFeedback.message_id, MessageFeedback.rating)
            .filter(
                MessageFeedback.user_id == current_user.id,
                MessageFeedback.message_id.in_([m.id for m in messages]),
            )
            .all()
        )
        feedback_by_message = {row.message_id: row.rating for row in feedback_rows}

    response = []
    for m in messages:
        item = MessageResponse.model_validate(m)
        item.translations = translations_by_message.get(m.id, [])
        item.feedback = feedback_by_message.get(m.id)
        response.append(item)
    return response


def _get_assistant_message(db: Session, chat: Chat, message_id: uuid.UUID) -> Message:
    message = db.query(Message).filter(Message.id == message_id, Message.chat_id == chat.id).first()
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")
    if message.role != MessageRole.assistant:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only answers can be rated.")
    return message


@router.put("/{chat_id}/messages/{message_id}/feedback", response_model=MessageFeedbackResponse)
def set_message_feedback(
    chat_id: uuid.UUID,
    message_id: uuid.UUID,
    payload: MessageFeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    """Rate an answer (helpful / not helpful / incorrect). One rating per user per answer;
    rating again replaces it. Used to evaluate retrieval and answer quality."""
    chat = _get_owned_chat(db, chat_id, current_user.id)
    message = _get_assistant_message(db, chat, message_id)
    row = (
        db.query(MessageFeedback)
        .filter(MessageFeedback.message_id == message.id, MessageFeedback.user_id == current_user.id)
        .first()
    )
    comment = (payload.comment or "").strip() or None
    if row:
        row.rating = payload.rating
        row.comment = comment
    else:
        db.add(MessageFeedback(message_id=message.id, user_id=current_user.id, rating=payload.rating, comment=comment))
    db.commit()
    return MessageFeedbackResponse(message_id=message.id, rating=payload.rating)


@router.delete("/{chat_id}/messages/{message_id}/feedback", response_model=MessageFeedbackResponse)
def clear_message_feedback(
    chat_id: uuid.UUID,
    message_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    chat = _get_owned_chat(db, chat_id, current_user.id)
    message = _get_assistant_message(db, chat, message_id)
    db.query(MessageFeedback).filter(
        MessageFeedback.message_id == message.id, MessageFeedback.user_id == current_user.id
    ).delete()
    db.commit()
    return MessageFeedbackResponse(message_id=message.id, rating=None)


@router.post("/{chat_id}/message")
async def send_message(
    chat_id: uuid.UUID,
    payload: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    chat = _get_owned_chat(db, chat_id, current_user.id)

    if not payload.content.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message cannot be empty.")

    check_and_record_usage(db, current_user, "message")

    user_message = Message(chat_id=chat.id, role=MessageRole.user, content=payload.content)
    db.add(user_message)
    db.commit()

    document_ids = _get_ready_document_ids(db, chat)

    prior_messages = (
        db.query(Message)
        .filter(Message.chat_id == chat.id, Message.id != user_message.id)
        .order_by(Message.created_at.desc())
        .limit(6)
        .all()
    )
    chat_history = [
        {"role": m.role.value, "content": m.content} for m in reversed(prior_messages)
    ]

    async def event_stream():
        full_answer = ""
        citations: list[dict] = []
        follow_ups: list[str] = []
        was_answered = True
        skip_log = False

        smalltalk_reply = detect_smalltalk_reply(user_message.content)
        if smalltalk_reply is not None:
            full_answer = smalltalk_reply
            yield f"event: token\ndata: {json.dumps({'content': full_answer})}\n\n"
        elif not document_ids:
            full_answer = (
                "This chat doesn't have any ready documents to search yet. If you just "
                "uploaded a file, wait for it to finish processing (check the sidebar for "
                "\"Ready\"), then ask again."
            )
            skip_log = True
            yield f"event: token\ndata: {json.dumps({'content': full_answer})}\n\n"
        else:
            async for event_type, payload_data in stream_rag_pipeline(
                question=user_message.content,
                chat_history=chat_history,
                user_id=current_user.id,
                document_ids=document_ids,
            ):
                if event_type == "token":
                    full_answer += payload_data
                    yield f"event: token\ndata: {json.dumps({'content': payload_data})}\n\n"
                elif event_type == "done":
                    citations = payload_data.get("citations", [])
                    follow_ups = payload_data.get("follow_ups", [])
                    was_answered = payload_data.get("was_answered", True)

        assistant_message = Message(
            chat_id=chat.id, role=MessageRole.assistant, content=full_answer, citations=citations
        )
        db.add(assistant_message)

        if not skip_log:
            db.add(
                QueryLog(
                    user_id=current_user.id,
                    chat_id=chat.id,
                    document_ids=[str(d) for d in document_ids],
                    workspace_id=chat.workspace_id,
                    question=user_message.content,
                    was_answered=was_answered,
                )
            )

        db.commit()

        yield (
            "event: done\ndata: "
            + json.dumps(
                {"citations": citations, "follow_ups": follow_ups, "message_id": str(assistant_message.id)}
            )
            + "\n\n"
        )

        # Auto-explain in the user's preferred language. This runs AFTER the English answer
        # and its "done" event have been sent, so it can never delay the English response.
        preferred = _preferred_explain_language(current_user)
        if preferred and smalltalk_reply is None and not skip_log and full_answer.strip():
            try:
                translation, _cached = await run_in_threadpool(
                    explain_with_cache, db, current_user, assistant_message, preferred, ExplainMode.translate
                )
                payload_out = {
                    "message_id": str(assistant_message.id),
                    "language": preferred.value,
                    "mode": ExplainMode.translate.value,
                    "text": translation.text,
                    "fidelity_warning": translation.fidelity_warning,
                }
                yield f"event: translation\ndata: {json.dumps(payload_out)}\n\n"
            except HTTPException as exc:
                # Quota exhausted (429): skip quietly, the English answer is already delivered.
                yield f"event: quota_reached\ndata: {json.dumps({'detail': exc.detail, 'message_id': str(assistant_message.id)})}\n\n"
            except Exception:
                logger.exception("Auto language explanation failed for message %s", assistant_message.id)
                yield f"event: translation_error\ndata: {json.dumps({'message_id': str(assistant_message.id)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/{chat_id}/explain", response_model=ExplainResponse)
async def explain_selection(
    chat_id: uuid.UUID,
    payload: ExplainRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chat = _get_owned_chat(db, chat_id, current_user.id)

    selected_text = payload.text.strip()
    if not selected_text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No text selected.")

    document_ids = _get_ready_document_ids(db, chat)

    question = (
        f'Explain this in simple words for a beginner, using the document as context: "{selected_text}". '
        "Start with one or two plain sentences saying what it means. If it is a formula, show it "
        "once, then say what each symbol stands for in a short list, and finish with a tiny worked "
        "example or intuition. Keep it short and easy to follow."
    )
    result = await run_rag_pipeline(
        question=question, chat_history=[], user_id=current_user.id, document_ids=document_ids
    )
    return ExplainResponse(explanation=result["answer"], citations=result["citations"])


@router.post("/{chat_id}/diagram", response_model=DiagramResponse)
def generate_chat_diagram(
    chat_id: uuid.UUID,
    payload: DiagramRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not is_feature_enabled("diagram_generation_enabled"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Diagram generation is temporarily unavailable.")

    check_and_record_usage(db, current_user, "diagram_infographic")

    chat = _get_owned_chat(db, chat_id, current_user.id)

    instruction = payload.instruction.strip()
    if not instruction:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Enter what you'd like diagrammed.")

    document_ids = _get_ready_document_ids(db, chat)
    if not document_ids:
        return DiagramResponse(
            possible=False, error="This chat doesn't have any ready documents to diagram yet."
        )

    if len(document_ids) > 1:
        chunks = search_multi_document(instruction, current_user.id, document_ids, top_k=8, per_doc_k=3)
    else:
        chunks = search(instruction, current_user.id, document_ids, top_k=8)

    if not chunks:
        return DiagramResponse(
            possible=False, error="Couldn't find anything relevant to diagram in this document."
        )

    mermaid_code = generate_diagram(instruction, chunks)
    if not mermaid_code:
        return DiagramResponse(
            possible=False,
            error="This content doesn't have a clear structure to diagram — try asking about a "
            "specific process or relationship in the document.",
        )

    message = Message(chat_id=chat.id, role=MessageRole.assistant, content=mermaid_code, content_type="mermaid")
    db.add(message)
    db.commit()
    db.refresh(message)

    return DiagramResponse(possible=True, message=message)


@router.post("/{chat_id}/infographic", response_model=InfographicResponse)
def generate_chat_infographic(
    chat_id: uuid.UUID,
    payload: InfographicRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not is_feature_enabled("infographic_generation_enabled"):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Infographic generation is temporarily unavailable.")

    check_and_record_usage(db, current_user, "diagram_infographic")

    chat = _get_owned_chat(db, chat_id, current_user.id)

    template = (payload.template or "auto").strip().lower()
    if template != "auto" and template not in VALID_TEMPLATES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"template must be one of: auto, {', '.join(sorted(VALID_TEMPLATES))}.",
        )

    instruction = (payload.instruction or "").strip()

    document_ids = _get_ready_document_ids(db, chat)
    if not document_ids:
        return InfographicResponse(
            possible=False, error="This chat doesn't have any ready documents to summarize yet."
        )

    query = instruction or "key facts, figures, and structure of this document"
    if len(document_ids) > 1:
        chunks = search_multi_document(query, current_user.id, document_ids, top_k=10, per_doc_k=3)
    else:
        chunks = search(query, current_user.id, document_ids, top_k=10)

    if not chunks:
        return InfographicResponse(
            possible=False, error="Couldn't find anything relevant to summarize in this document."
        )

    result = extract_infographic_data(chunks, instruction, template)
    if not result:
        return InfographicResponse(
            possible=False,
            error="This content doesn't have enough structured information for an infographic — "
            "try generating a plain summary instead.",
        )

    resolved_template, data = result
    content = json.dumps({"template": resolved_template, "data": data})
    message = Message(chat_id=chat.id, role=MessageRole.assistant, content=content, content_type="infographic")
    db.add(message)
    db.commit()
    db.refresh(message)

    return InfographicResponse(possible=True, message=message)


@router.delete("/{chat_id}/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_message(
    chat_id: uuid.UUID,
    message_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove a single message — mainly for clearing a diagram generation that came out
    malformed, without deleting the whole chat."""
    chat = _get_owned_chat(db, chat_id, current_user.id)
    message = db.query(Message).filter(Message.id == message_id, Message.chat_id == chat.id).first()
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")
    db.delete(message)
    db.commit()


@router.get("/{chat_id}/export")
def export_chat(
    chat_id: uuid.UUID,
    format: str = "markdown",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if format not in ("markdown", "pdf"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="format must be 'markdown' or 'pdf'.")

    chat = _get_owned_chat(db, chat_id, current_user.id)
    messages = db.query(Message).filter(Message.chat_id == chat.id).order_by(Message.created_at.asc()).all()

    if chat.workspace_id:
        document_filenames = [
            row.filename
            for row in db.query(Document.filename)
            .join(WorkspaceDocument, WorkspaceDocument.document_id == Document.id)
            .filter(WorkspaceDocument.workspace_id == chat.workspace_id)
            .all()
        ]
    else:
        document_filenames = [
            row.filename
            for row in db.query(Document.filename)
            .join(ChatDocument, ChatDocument.document_id == Document.id)
            .filter(ChatDocument.chat_id == chat.id)
            .all()
        ]

    safe_title = re.sub(r"[^\w\-]+", "_", chat.title or "echolearn_chat").strip("_") or "echolearn_chat"

    if format == "markdown":
        content = build_markdown(chat, messages, document_filenames)
        return Response(
            content=content,
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="{safe_title}.md"'},
        )

    pdf_bytes = build_pdf(chat, messages, document_filenames)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_title}.pdf"'},
    )


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat(
    chat_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    chat = _get_owned_chat(db, chat_id, current_user.id)
    db.delete(chat)
    db.commit()
