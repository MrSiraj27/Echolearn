"""Persistence for Tutor Mode. New sessions are conversational (app/rag/tutor_chat.py): the
tutor explains the chosen topic, then answers the student's questions with the whole chat as
memory. Sessions from the earlier question-and-hint version can still be opened and ended."""

import logging
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import case
from sqlalchemy.orm import Session

from app.core.usage import enforce_quota, record_usage
from app.models import TutorConceptState, TutorSession, TutorTurn, User
from app.rag import tutor_chat as tc
from app.rag import tutor_graph as tg
from app.study.card_service import create_review_cards

logger = logging.getLogger(__name__)

CHAT_MODE = "chat"

# ------------------------------------------------------------------ state <-> dict


# A question and its answer are saved together and can get the same timestamp (the Windows
# clock is coarse), so the student's message sorts first on a tie.
TURN_ORDER = (TutorTurn.created_at.asc(), case((TutorTurn.role == "student", 0), else_=1))


def ordered_turns(db: Session, session: TutorSession) -> list[TutorTurn]:
    return db.query(TutorTurn).filter(TutorTurn.session_id == session.id).order_by(*TURN_ORDER).all()


def ordered_states(db: Session, session: TutorSession) -> list[TutorConceptState]:
    return (
        db.query(TutorConceptState)
        .filter(TutorConceptState.session_id == session.id)
        .order_by(TutorConceptState.concept_index.asc())
        .all()
    )


def state_to_dict(row: TutorConceptState) -> dict:
    return {
        "attempts": row.attempts, "hints_used": row.hints_used, "revealed": row.revealed, "mastered": row.mastered,
        "phase": row.phase, "hint_level": row.hint_level, "current_question": row.current_question,
        "check_attempts": row.check_attempts,
    }


def apply_state(row: TutorConceptState, data: dict) -> None:
    for key in ("attempts", "hints_used", "revealed", "mastered", "phase", "hint_level", "current_question", "check_attempts"):
        setattr(row, key, data[key])


def concepts_of(session: TutorSession) -> list[dict]:
    return (session.plan or {}).get("concepts", [])


def is_finished(session: TutorSession, states: list[TutorConceptState]) -> bool:
    if session.status != "active":
        return False
    if is_chat(session):
        return False  # a chat never runs out: it is limited only by the plan's normal message quota
    return session.turn_count >= session.max_turns or all(s.phase == "done" for s in states)


def progress_of(session: TutorSession, states: list[TutorConceptState]) -> dict:
    concepts = concepts_of(session)
    idx = min(session.current_step, max(len(concepts) - 1, 0))
    current = states[idx] if states else None
    return {
        "concept_index": idx,
        "total_concepts": len(concepts),
        "mastered_count": sum(1 for s in states if s.mastered),
        "revealed_count": sum(1 for s in states if s.revealed),
        "hint_level": current.hint_level if current else 0,
        "phase": current.phase if current else "starter",
        "concepts": [
            {
                "index": s.concept_index, "name": s.concept, "phase": s.phase, "mastered": s.mastered,
                "revealed": s.revealed, "attempts": s.attempts, "hints_used": s.hints_used,
            }
            for s in states
        ],
    }


def serialize_session(db: Session, session: TutorSession, with_turns: bool = True) -> dict:
    states = ordered_states(db, session)
    turns = []
    if with_turns:
        turns = ordered_turns(db, session)
    return {
        "id": session.id, "title": session.title, "topic": session.topic, "level": session.level,
        "language": session.language, "status": session.status, "turn_count": session.turn_count,
        "max_turns": session.max_turns, "document_ids": session.document_ids or [],
        "workspace_id": session.workspace_id, "created_at": session.created_at, "completed_at": session.completed_at,
        "summary": session.summary, "progress": progress_of(session, states),
        "mode": "chat" if is_chat(session) else "lesson",
        "finished": is_finished(session, states), "turns": turns,
    }


def _public_refs(concept: dict) -> list[dict]:
    return [{k: v for k, v in s.items() if k != "source_chunk_id"} for s in concept.get("sources", [])]


# ------------------------------------------------------------------ create


def create_session(
    db: Session, user: User, topic: str, document_ids: list[uuid.UUID], workspace_id: uuid.UUID | None,
    level: str, language: str, max_turns: int,
) -> TutorSession:
    """Checks the documents cover the topic (raises tg.TutorNotCovered), then stores the session.
    The opening explanation is streamed afterwards by POST /tutor/sessions/{id}/start. Quota is
    charged only after the session was created."""
    enforce_quota(db, user, "tutor_session")
    chunks = tc.topic_material(user.id, document_ids, topic)
    session = TutorSession(
        user_id=user.id, title=f"Tutor: {topic}"[:120], document_ids=[str(d) for d in document_ids],
        workspace_id=workspace_id, topic=topic, level=level, language=language, status="active",
        turn_count=0, max_turns=max_turns, plan={"mode": CHAT_MODE, "sources": tc.source_refs(chunks)},
        current_step=0,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    record_usage(db, user.id, "tutor_session")  # only now that everything succeeded
    return session


def is_chat(session: TutorSession) -> bool:
    return (session.plan or {}).get("mode") == CHAT_MODE


def chat_history(db: Session, session: TutorSession) -> list[dict]:
    """Every message of the conversation so far, oldest first: the tutor's memory."""
    turns = ordered_turns(db, session)
    return [{"role": t.role, "content": t.content} for t in turns if t.role in ("student", "tutor") and t.content]


def document_ids_of(session: TutorSession) -> list[uuid.UUID]:
    return [uuid.UUID(str(d)) for d in (session.document_ids or [])]


def save_chat_turns(
    db: Session, user: User, session: TutorSession, question: str | None, answer: str, refs: list[dict], turn_type: str
) -> TutorTurn:
    """Store the student's question (if any) and the tutor's reply; charge one message for a question."""
    now = datetime.now(timezone.utc)
    if question:
        db.add(TutorTurn(
            session_id=session.id, step_index=session.turn_count, role="student", content=question, created_at=now,
        ))
    turn = TutorTurn(  # always after the question, even when the clock hasn't moved
        session_id=session.id, step_index=session.turn_count, role="tutor", content=answer,
        turn_type=turn_type, source_refs=refs, created_at=now + timedelta(milliseconds=1),
    )
    db.add(turn)
    if question:
        session.turn_count += 1
    db.commit()
    db.refresh(turn)
    if question:
        record_usage(db, user.id, "message")
    return turn


# ------------------------------------------------------------------ end + cards


def end_session(db: Session, user: User, session: TutorSession) -> TutorSession:
    """Generate the summary, turn revealed / not-mastered concepts into ReviewCards (deduped by
    the shared card service), and complete the session. Safe to call twice."""
    if session.status == "completed" and (session.summary or is_chat(session)):
        return session
    if is_chat(session):
        session.status = "completed"
        session.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(session)
        return session

    states = ordered_states(db, session)
    concepts = concepts_of(session)
    touched = [
        i for i, s in enumerate(states)
        if s.attempts > 0 or s.hints_used > 0 or s.revealed or s.mastered or s.phase == "done"
    ]
    state_dicts = [state_to_dict(states[i]) for i in touched]
    summary = tg.get_tutor_graph().invoke({
        "user_id": str(user.id), "language": session.language, "action": "end",
        "concepts": [concepts[i] for i in touched], "states": state_dicts,
    })["summary"]

    # Cards for concepts that were revealed or not mastered; never for mastered ones.
    cards_added = 0
    by_document: dict[str, list[dict]] = {}
    for i in touched:
        s, c = states[i], concepts[i]
        if s.mastered or not c.get("sources"):
            continue
        src = c["sources"][0]
        if not src.get("document_id"):
            continue
        by_document.setdefault(src["document_id"], []).append({
            "question": c["starter_question"],
            "answer": f"{c['key_idea']} " + "; ".join(c["expected_points"]),
            "question_type": "short_answer",
            "source_chunk_id": src.get("source_chunk_id"),
        })
    for document_id, items in by_document.items():
        try:
            cards_added += len(create_review_cards(db, user.id, uuid.UUID(document_id), items, commit=True))
        except Exception:
            logger.warning("Couldn't create review cards for tutor session %s", session.id, exc_info=True)
            db.rollback()

    summary["cards_added"] = cards_added
    mastered = sum(1 for s in states if s.mastered)
    summary["mastered_count"] = mastered
    summary["total_concepts"] = len(concepts)

    session.summary = summary
    session.status = "completed"
    session.completed_at = datetime.now(timezone.utc)
    lines = [f"You mastered {mastered} of {len(concepts)} concepts."]
    if cards_added:
        lines.append(f"I added {cards_added} flashcard{'s' if cards_added != 1 else ''} to your Daily Review for the ones to revisit.")
    db.add(TutorTurn(
        session_id=session.id, step_index=session.current_step, role="tutor", content=" ".join(lines), turn_type="summary",
    ))
    db.commit()
    db.refresh(session)
    return session
