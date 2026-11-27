import json
import logging
import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.languages import Language
from app.core.limits import get_effective_limits
from app.core.security import block_if_impersonating, get_current_user
from app.core.usage import enforce_quota
from app.models import TutorConceptState, TutorSession, TutorTurn, User, Workspace, WorkspaceDocument
from app.practice.paper_routes import _validate_source_documents
from app.rag import language_explainer as lang
from app.rag import tutor_chat as tc
from app.rag import tutor_graph as tg
from app.tutor import service
from app.tutor.schemas import (
    CreateTutorSessionRequest,
    TutorActionResponse,
    TutorMessageRequest,
    TutorSessionListItem,
    TutorSessionResponse,
    TutorTurnResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tutor", tags=["tutor"])


def _get_owned(db: Session, session_id: uuid.UUID, user_id: uuid.UUID, lock: bool = False) -> TutorSession:
    query = db.query(TutorSession).filter(TutorSession.id == session_id, TutorSession.user_id == user_id)
    if lock:
        query = query.with_for_update()  # two quick taps must not apply the same turn twice
    session = query.first()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tutor session not found.")
    return session


def _turn_response(turn: TutorTurn) -> TutorTurnResponse:
    return TutorTurnResponse.model_validate(turn, from_attributes=True)


def _session_response(db: Session, session: TutorSession) -> TutorSessionResponse:
    return TutorSessionResponse(**service.serialize_session(db, session))


# ---------------------------------------------------------------- create


@router.post("/sessions", response_model=TutorSessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    payload: CreateTutorSessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    limits = get_effective_limits(current_user)
    language = payload.language or (
        current_user.preferred_language if current_user.preferred_language in ("ur", "roman_ur") else "en"
    )
    try:
        Language(language)
    except ValueError:
        language = "en"

    if payload.level not in (limits.get("tutor_levels_allowed") or []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"The {payload.level.replace('_', '-')} level isn't available on your plan. Upgrade to use it.",
        )
    if language not in (limits.get("tutor_languages_allowed") or []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tutoring in this language isn't available on your plan. Upgrade to use it.",
        )

    if payload.workspace_id:
        workspace = db.query(Workspace).filter(Workspace.id == payload.workspace_id, Workspace.user_id == current_user.id).first()
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found.")
        document_ids = [
            r.document_id for r in db.query(WorkspaceDocument).filter(WorkspaceDocument.workspace_id == workspace.id).all()
        ]
    else:
        document_ids = list(dict.fromkeys(payload.document_ids))
    _validate_source_documents(db, current_user, document_ids)  # ownership + readiness for every id

    enforce_quota(db, current_user, "tutor_session")  # fail fast, before any model call

    cap = limits.get("tutor_max_turns_per_session")
    max_turns = min(tg.DEFAULT_MAX_TURNS, cap) if cap else tg.DEFAULT_MAX_TURNS

    try:
        session = service.create_session(
            db, current_user, payload.topic.strip(), document_ids, payload.workspace_id, payload.level, language, max_turns
        )
    except tg.TutorNotCovered as exc:
        # A polite refusal: nothing was created and no quota was used.
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except tg.TutorError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    return _session_response(db, session)


# ---------------------------------------------------------------- read / delete


@router.get("/sessions", response_model=list[TutorSessionListItem])
def list_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The student's tutor chats, most recently used first, each with its last message."""
    last_at = (
        db.query(TutorTurn.session_id, func.max(TutorTurn.created_at).label("last_at"))
        .join(TutorSession, TutorSession.id == TutorTurn.session_id)
        .filter(TutorSession.user_id == current_user.id)
        .group_by(TutorTurn.session_id)
        .subquery()
    )
    rows = (
        db.query(TutorSession, last_at.c.last_at)
        .outerjoin(last_at, last_at.c.session_id == TutorSession.id)
        .filter(TutorSession.user_id == current_user.id)
        .order_by(func.coalesce(last_at.c.last_at, TutorSession.created_at).desc())
        .limit(100)
        .all()
    )
    out = []
    for s, last in rows:
        turns = service.ordered_turns(db, s)
        last_turn = turns[-1] if turns else None
        preview = None
        if last_turn and last_turn.content:
            text = re.sub(r"[*_#`>|$\-]+", " ", last_turn.content)
            preview = re.sub(r"\s+", " ", text).strip()[:140]
        mastered = db.query(TutorConceptState).filter(
            TutorConceptState.session_id == s.id, TutorConceptState.mastered.is_(True)
        ).count()
        out.append(TutorSessionListItem(
            id=s.id, title=s.title, topic=s.topic, level=s.level, status=s.status, turn_count=s.turn_count,
            mastered_count=mastered, total_concepts=len(service.concepts_of(s)), created_at=s.created_at,
            last_activity_at=last or s.created_at, preview=preview,
            mode="chat" if service.is_chat(s) else "lesson",
        ))
    return out


@router.get("/sessions/{session_id}", response_model=TutorSessionResponse)
def get_session(session_id: uuid.UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Full transcript + progress; this is also how a reloaded page resumes mid-session."""
    return _session_response(db, _get_owned(db, session_id, current_user.id))


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    session = _get_owned(db, session_id, current_user.id)
    db.query(TutorTurn).filter(TutorTurn.session_id == session.id).delete()
    db.query(TutorConceptState).filter(TutorConceptState.session_id == session.id).delete()
    db.delete(session)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- end


@router.post("/sessions/{session_id}/end", response_model=TutorActionResponse)
def end_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    """Close the session (older question-and-hint sessions also get their summary and flashcards)."""
    session = _get_owned(db, session_id, current_user.id, lock=True)
    try:
        session = service.end_session(db, current_user, session)
    except Exception:
        logger.exception("Ending tutor session %s failed", session_id)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail="Couldn't finish the session just now. Please try again."
        )
    last = (
        db.query(TutorTurn).filter(TutorTurn.session_id == session.id).order_by(TutorTurn.created_at.desc()).first()
    )
    return TutorActionResponse(turn=_turn_response(last) if last else None, session=_session_response(db, session))


# ---------------------------------------------------------------- conversation (SSE)


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _stream_reply(messages: list[dict], language: str, user_id: uuid.UUID):
    """Yields (piece, full_text_so_far). English streams token by token; Urdu and Roman Urdu are
    generated whole, checked for the right script, then sent in pieces."""
    text = ""
    if language == "en":
        iterator = tg.stream_text(messages, user_id)
        while True:  # one network read at a time, off the event loop
            piece = await run_in_threadpool(next, iterator, None)
            if piece is None:
                break
            text += piece
            yield piece, text
        return
    raw = await run_in_threadpool(tg.generate_text, messages, user_id)
    if lang._script_problem(Language(language), raw):
        raw = ""
    for i in range(0, len(raw), 40):
        text += raw[i : i + 40]
        yield raw[i : i + 40], text


FALLBACK_REPLY = "Sorry, I couldn't answer just now. Please ask again in a moment."


@router.post("/sessions/{session_id}/start")
async def start_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    """Stream the opening explanation of the chosen topic. Does nothing if it already exists
    (for example after a page reload). Events: token*, then done {turn_id, source_refs}."""
    session = _get_owned(db, session_id, current_user.id, lock=True)
    if not service.is_chat(session):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This session uses the older tutor format.")
    if service.chat_history(db, session):
        async def already():
            yield _sse("done", {"already_started": True})
        return StreamingResponse(already(), media_type="text/event-stream")

    document_ids = service.document_ids_of(session)

    async def event_stream():
        try:
            chunks = await run_in_threadpool(tc.topic_material, current_user.id, document_ids, session.topic)
        except tg.TutorNotCovered as exc:
            yield _sse("error", {"detail": str(exc)})
            return
        messages = tc.explanation_messages(session.topic, session.level, session.language, chunks)
        text = ""
        try:
            async for piece, text in _stream_reply(messages, session.language, current_user.id):
                yield _sse("token", {"content": piece})
        except Exception:
            logger.exception("Tutor explanation failed for session %s", session_id)
        if not text.strip():
            yield _sse("error", {"detail": "The tutor couldn't prepare the explanation just now. Please try again."})
            return
        refs = tc.source_refs(chunks)
        turn = service.save_chat_turns(db, current_user, session, None, text, refs, "explanation")
        yield _sse("done", {"turn_id": str(turn.id), "source_refs": refs})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/sessions/{session_id}/message")
async def send_message(
    session_id: uuid.UUID,
    payload: TutorMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    """Answer the student's question with the whole conversation as memory and stream it.
    Events: token*, then done {turn_id, source_refs, turn_count}."""
    session = _get_owned(db, session_id, current_user.id, lock=True)
    if not service.is_chat(session):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This session uses the older tutor format. Start a new session to chat with the tutor.",
        )
    if session.status != "active":
        # A saved chat can always be picked up again where the student left it.
        session.status = "active"
        session.completed_at = None
        db.commit()
    enforce_quota(db, current_user, "message")  # charged only after a successful answer

    question = payload.content.strip()
    history = service.chat_history(db, session)
    previous = next((t["content"] for t in reversed(history) if t["role"] == "student"), None)
    document_ids = service.document_ids_of(session)

    async def event_stream():
        try:
            chunks = await run_in_threadpool(
                tc.question_material, current_user.id, document_ids, session.topic, question, previous
            )
        except Exception:
            logger.exception("Tutor retrieval failed for session %s", session_id)
            chunks = []
        messages = tc.answer_messages(session.topic, session.level, session.language, history, question, chunks)
        text = ""
        try:
            async for piece, text in _stream_reply(messages, session.language, current_user.id):
                yield _sse("token", {"content": piece})
        except Exception:
            logger.exception("Tutor answer failed for session %s", session_id)
        if not text.strip():
            yield _sse("token", {"content": FALLBACK_REPLY})
            yield _sse("done", {"retry": True})
            return
        refs = tc.source_refs(chunks)
        turn = service.save_chat_turns(db, current_user, session, question, text, refs, "answer")
        yield _sse("done", {
            "turn_id": str(turn.id),
            "source_refs": refs,
            "turn_count": session.turn_count,
        })

    return StreamingResponse(event_stream(), media_type="text/event-stream")
