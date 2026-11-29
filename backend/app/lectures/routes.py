"""Lecture Studio routes: plan a lecture from the teacher's material, let the teacher edit and
approve the outline, build the slides in the background, then edit, fix and export them."""

import logging
import re
import threading
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.core.database import SessionLocal, get_db
from app.core.security import block_if_impersonating, get_current_user
from app.core.usage import enforce_quota, record_usage
from app.lectures.docx_export import build_handout_docx, build_teacher_pack_docx
from app.lectures.pptx_export import build_pptx
from app.models import Document, Lecture, LectureStatus, User
from app.practice.paper_routes import _validate_source_documents
from app.rag import lecture_generator as gen

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/lectures", tags=["lectures"])

USAGE_EVENT = "lecture"
MAX_TOPICS = 8
STALE_MINUTES = 20
_slots = threading.BoundedSemaphore(2)  # lectures built at once on the whole server
SLOT_WAIT_SECONDS = 300
IN_PROGRESS = (LectureStatus.drafting, LectureStatus.building)


# ---------------------------------------------------------------- schemas


class CreateLectureRequest(BaseModel):
    document_ids: list[uuid.UUID]
    title: str | None = Field(default=None, max_length=120)
    subject: str | None = Field(default=None, max_length=80)
    level: str = "secondary"
    duration_minutes: int = 45
    language: str = "en"
    topics: list[str] = []

    @field_validator("level")
    @classmethod
    def known_level(cls, v: str) -> str:
        if v not in gen.LEVELS:
            raise ValueError("Unknown class level.")
        return v

    @field_validator("duration_minutes")
    @classmethod
    def known_duration(cls, v: int) -> int:
        if v not in gen.DURATIONS:
            raise ValueError("Choose 30, 45, 60 or 90 minutes.")
        return v

    @field_validator("language")
    @classmethod
    def known_language(cls, v: str) -> str:
        if v not in gen.LANGUAGES:
            raise ValueError("Choose English, Urdu or Roman Urdu.")
        return v


class OutlineSection(BaseModel):
    id: str | None = None
    title: str = Field(max_length=120)
    points: list[str] = []
    minutes: int = Field(default=8, ge=2, le=60)


class UpdateOutlineRequest(BaseModel):
    title: str = Field(max_length=120)
    objectives: list[str] = []
    hook: str = Field(default="", max_length=300)
    sections: list[OutlineSection]


class UpdateSlidesRequest(BaseModel):
    slides: list[dict]


class ImproveSlideRequest(BaseModel):
    action: str


# ---------------------------------------------------------------- helpers


def require_teacher(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_teacher:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Lecture Studio is for teacher accounts. Sign up as a teacher to use it.",
        )
    return current_user


def _get_owned(db: Session, lecture_id: uuid.UUID, user_id: uuid.UUID) -> Lecture:
    lecture = db.query(Lecture).filter(Lecture.id == lecture_id, Lecture.user_id == user_id).first()
    if not lecture:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lecture not found.")
    return lecture


def _clean_list(values: list[str], limit: int, length: int) -> list[str]:
    out = []
    for v in values:
        v = re.sub(r"\s+", " ", v or "").strip()[:length]
        if v and v.lower() not in {x.lower() for x in out}:
            out.append(v)
    return out[:limit]


def _safe_filename(title: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", title).strip("_")[:60] or "lecture"


def _doc_ids(lecture: Lecture) -> list[uuid.UUID]:
    return [uuid.UUID(d) for d in lecture.document_ids]


def _outline_view(outline: dict | None) -> dict | None:
    """The outline for the page: the plan itself and which file/page each section uses,
    without the full source excerpts (large, and only the server needs them)."""
    if not outline:
        return None
    by_id = {m["id"]: m for m in outline.get("material") or []}
    view = {k: v for k, v in outline.items() if k != "material"}
    view["sections"] = [
        {**s, "sources": list({(by_id[i]["filename"], by_id[i]["ref"]): {"filename": by_id[i]["filename"], "ref": by_id[i]["ref"]}
                               for i in s.get("source_ids", []) if i in by_id}.values())}
        for s in outline.get("sections", [])
    ]
    view["material_count"] = len(by_id)
    return view


def _detail(lecture: Lecture) -> dict:
    return {
        "id": str(lecture.id), "title": lecture.title, "subject": lecture.subject, "level": lecture.level,
        "level_label": gen.LEVEL_NAMES.get(lecture.level, lecture.level), "duration_minutes": lecture.duration_minutes,
        "language": lecture.language, "topics": lecture.topics or [], "document_ids": lecture.document_ids,
        "status": lecture.status.value, "progress": lecture.progress, "progress_label": lecture.progress_label,
        "error_message": lecture.error_message, "outline": _outline_view(lecture.outline), "content": lecture.content,
        "created_at": lecture.created_at, "updated_at": lecture.updated_at,
    }


def _set_progress(lecture_id: uuid.UUID):
    def update(percent: int, label: str) -> None:
        db = SessionLocal()
        try:
            row = db.query(Lecture).filter(Lecture.id == lecture_id).first()
            if row:
                row.progress, row.progress_label = percent, label
                db.commit()
        finally:
            db.close()

    return update


def _fail(lecture_id: uuid.UUID, message: str, back_to_outline: bool) -> None:
    db = SessionLocal()
    try:
        row = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if row:
            # A failed build keeps the approved outline, so the teacher can simply try again.
            row.status = LectureStatus.outline_ready if back_to_outline and row.outline else LectureStatus.failed
            row.error_message = message
            row.progress, row.progress_label = 0, None
            db.commit()
    finally:
        db.close()


def run_plan_task(lecture_id: uuid.UUID) -> None:
    got = _slots.acquire(timeout=SLOT_WAIT_SECONDS)
    db = SessionLocal()
    try:
        if not got:
            _fail(lecture_id, "The server is busy right now. Please try again in a minute.", False)
            return
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture:
            return
        names = {str(d.id): d.filename for d in db.query(Document).filter(Document.id.in_(_doc_ids(lecture))).all()}
        try:
            outline = gen.plan_outline(
                lecture.user_id, _doc_ids(lecture), names, subject=lecture.subject, level=lecture.level,
                duration=lecture.duration_minutes, language=lecture.language, topics=lecture.topics or [],
                progress=_set_progress(lecture_id),
            )
        except gen.LectureError as exc:
            _fail(lecture_id, str(exc), False)
            return
        except Exception:
            logger.exception("Lecture planning crashed for %s", lecture_id)
            _fail(lecture_id, "Something went wrong while planning this lecture. Please try again.", False)
            return
        db.expire_all()
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture:
            return
        if lecture.title == "Untitled lecture":
            lecture.title = outline["title"] or lecture.title
        else:
            outline["title"] = lecture.title  # the teacher's own title wins
        lecture.outline = outline
        lecture.status = LectureStatus.outline_ready
        lecture.progress, lecture.progress_label, lecture.error_message = 100, None, None
        db.commit()
    finally:
        if got:
            _slots.release()
        db.close()


def run_build_task(lecture_id: uuid.UUID) -> None:
    got = _slots.acquire(timeout=SLOT_WAIT_SECONDS)
    db = SessionLocal()
    try:
        if not got:
            _fail(lecture_id, "The server is busy right now. Please try again in a minute.", True)
            return
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture or not lecture.outline:
            return
        outline = dict(lecture.outline)
        outline["material"] = [dict(m) for m in outline.get("material") or []]
        outline["sections"] = [dict(s) for s in outline.get("sections") or []]
        first_build = lecture.content is None
        try:
            content = gen.build_lecture(
                outline=outline, title=lecture.title, subject=lecture.subject, level=lecture.level,
                duration=lecture.duration_minutes, language=lecture.language, user_id=lecture.user_id,
                document_ids=_doc_ids(lecture), progress=_set_progress(lecture_id),
            )
        except gen.LectureError as exc:
            _fail(lecture_id, str(exc), True)
            return
        except Exception:
            logger.exception("Lecture build crashed for %s", lecture_id)
            _fail(lecture_id, "Something went wrong while writing the slides. Please try again.", True)
            return
        db.expire_all()
        lecture = db.query(Lecture).filter(Lecture.id == lecture_id).first()
        if not lecture:
            return
        lecture.outline = outline  # sections may have gained source excerpts
        lecture.content = content
        lecture.status = LectureStatus.ready
        lecture.progress, lecture.progress_label, lecture.error_message = 100, None, None
        db.commit()
        if first_build:
            # Charged only once a lecture is fully built: planning or a failure uses no quota.
            record_usage(db, lecture.user_id, USAGE_EVENT)
    finally:
        if got:
            _slots.release()
        db.close()


def fail_interrupted_lectures() -> int:
    """At startup: work that was running belongs to a process that no longer exists."""
    db = SessionLocal()
    try:
        stuck = db.query(Lecture).filter(Lecture.status.in_(IN_PROGRESS)).all()
        for row in stuck:
            row.status = LectureStatus.outline_ready if row.outline else LectureStatus.failed
            row.error_message = "This was interrupted by a server restart. Please try again."
            row.progress, row.progress_label = 0, None
        db.commit()
        return len(stuck)
    except Exception:
        logger.exception("Couldn't clean up interrupted lectures")
        db.rollback()
        return 0
    finally:
        db.close()


def _ensure_not_busy(db: Session, user: User) -> None:
    busy = (
        db.query(Lecture)
        .filter(
            Lecture.user_id == user.id, Lecture.status.in_(IN_PROGRESS),
            Lecture.updated_at >= datetime.now(timezone.utc) - timedelta(minutes=STALE_MINUTES),
        )
        .count()
    )
    if busy:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Another lecture is being prepared. Wait for it to finish first.",
        )


def _require_ready(lecture: Lecture) -> dict:
    if lecture.status != LectureStatus.ready or not lecture.content:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This lecture isn't ready yet.")
    return lecture.content


def _save_content(db: Session, lecture: Lecture, content: dict) -> None:
    lecture.content = content
    flag_modified(lecture, "content")
    db.commit()


# ---------------------------------------------------------------- routes


@router.get("/")
def list_lectures(current_user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    rows = db.query(Lecture).filter(Lecture.user_id == current_user.id).order_by(Lecture.updated_at.desc()).limit(100).all()
    return [
        {
            "id": str(r.id), "title": r.title, "subject": r.subject, "level_label": gen.LEVEL_NAMES.get(r.level, r.level),
            "duration_minutes": r.duration_minutes, "language": r.language, "status": r.status.value,
            "slide_count": len((r.content or {}).get("slides", [])), "updated_at": r.updated_at,
        }
        for r in rows
    ]


@router.post("/", status_code=status.HTTP_202_ACCEPTED)
def create_lecture(
    payload: CreateLectureRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    document_ids = list(dict.fromkeys(payload.document_ids))
    _validate_source_documents(db, current_user, document_ids)
    _ensure_not_busy(db, current_user)
    enforce_quota(db, current_user, USAGE_EVENT)
    lecture = Lecture(
        user_id=current_user.id, title=(payload.title or "").strip()[:120] or "Untitled lecture",
        subject=(payload.subject or "").strip()[:80] or None, level=payload.level,
        duration_minutes=payload.duration_minutes, language=payload.language,
        topics=_clean_list(payload.topics, MAX_TOPICS, 80) or None, document_ids=[str(d) for d in document_ids],
        status=LectureStatus.drafting, progress=2, progress_label="Getting started",
    )
    db.add(lecture)
    db.commit()
    background_tasks.add_task(run_plan_task, lecture.id)
    return {"id": str(lecture.id), "status": lecture.status.value}


@router.get("/{lecture_id}")
def get_lecture(lecture_id: uuid.UUID, current_user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    return _detail(_get_owned(db, lecture_id, current_user.id))


@router.put("/{lecture_id}/outline")
def update_outline(
    lecture_id: uuid.UUID, payload: UpdateOutlineRequest,
    current_user: User = Depends(require_teacher), db: Session = Depends(get_db),
):
    lecture = _get_owned(db, lecture_id, current_user.id)
    if lecture.status != LectureStatus.outline_ready or not lecture.outline:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The outline can only be changed before the slides are made.")
    if not payload.sections:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Keep at least one topic.")
    if len(payload.sections) > gen.MAX_SECTIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Use at most {gen.MAX_SECTIONS} topics.")
    old = {s["id"]: s for s in lecture.outline.get("sections", [])}
    sections = []
    for s in payload.sections:
        title = re.sub(r"\s+", " ", s.title).strip()
        if not title:
            continue
        previous = old.get(s.id or "")
        sections.append({
            "id": previous["id"] if previous else uuid.uuid4().hex[:8], "title": title[:90],
            "points": _clean_list(s.points, 5, 160), "minutes": s.minutes,
            # an edited topic keeps its linked material; a new one finds its own when built
            "source_ids": previous.get("source_ids", []) if previous else [],
        })
    if not sections:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Every topic needs a title.")
    outline = dict(lecture.outline)
    outline.update({
        "title": payload.title.strip()[:100], "objectives": _clean_list(payload.objectives, 6, 160),
        "hook": payload.hook.strip()[:240], "sections": sections,
    })
    lecture.outline = outline
    lecture.title = outline["title"] or lecture.title
    flag_modified(lecture, "outline")
    db.commit()
    return _detail(lecture)


@router.post("/{lecture_id}/build", status_code=status.HTTP_202_ACCEPTED)
def build(
    lecture_id: uuid.UUID, background_tasks: BackgroundTasks,
    current_user: User = Depends(require_teacher), db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    lecture = _get_owned(db, lecture_id, current_user.id)
    if lecture.status != LectureStatus.outline_ready or not lecture.outline:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Approve the outline first.")
    _ensure_not_busy(db, current_user)
    lecture.status, lecture.progress, lecture.progress_label, lecture.error_message = (
        LectureStatus.building, 2, "Getting started", None,
    )
    db.commit()
    background_tasks.add_task(run_build_task, lecture.id)
    return {"id": str(lecture.id), "status": lecture.status.value}


@router.post("/{lecture_id}/retry", status_code=status.HTTP_202_ACCEPTED)
def retry(
    lecture_id: uuid.UUID, background_tasks: BackgroundTasks,
    current_user: User = Depends(require_teacher), db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    """Plan again after a failed plan (a failed build already returns to the outline)."""
    lecture = _get_owned(db, lecture_id, current_user.id)
    if lecture.status != LectureStatus.failed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This lecture didn't fail.")
    _ensure_not_busy(db, current_user)
    lecture.status, lecture.progress, lecture.progress_label, lecture.error_message = (
        LectureStatus.drafting, 2, "Getting started", None,
    )
    db.commit()
    background_tasks.add_task(run_plan_task, lecture.id)
    return {"id": str(lecture.id), "status": lecture.status.value}


@router.post("/{lecture_id}/back-to-outline")
def back_to_outline(lecture_id: uuid.UUID, current_user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Change the plan and build the slides again (the current slides are replaced then)."""
    lecture = _get_owned(db, lecture_id, current_user.id)
    if lecture.status != LectureStatus.ready or not lecture.outline:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This lecture can't go back to its outline now.")
    lecture.status = LectureStatus.outline_ready
    db.commit()
    return _detail(lecture)


@router.post("/{lecture_id}/keep-slides")
def keep_slides(lecture_id: uuid.UUID, current_user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Leave the plan unchanged and go back to the slides already made."""
    lecture = _get_owned(db, lecture_id, current_user.id)
    if lecture.status != LectureStatus.outline_ready or not lecture.content:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="There are no slides to go back to.")
    lecture.status, lecture.error_message = LectureStatus.ready, None
    db.commit()
    return _detail(lecture)


@router.put("/{lecture_id}/slides")
def update_slides(
    lecture_id: uuid.UUID, payload: UpdateSlidesRequest,
    current_user: User = Depends(require_teacher), db: Session = Depends(get_db),
):
    lecture = _get_owned(db, lecture_id, current_user.id)
    content = dict(_require_ready(lecture))
    if not payload.slides:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Keep at least one slide.")
    if len(payload.slides) > gen.MAX_SLIDES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"A lecture can have at most {gen.MAX_SLIDES} slides.")
    material = {m["id"]: m for m in (lecture.outline or {}).get("material") or []}
    slides, seen = [], set()
    for raw in payload.slides:
        slide = gen.clean_slide(raw, material, keep_id=None)
        if not slide:
            continue
        if slide["id"] in seen:
            slide["id"] = uuid.uuid4().hex[:8]
        seen.add(slide["id"])
        slides.append(slide)
    if not slides:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Every slide needs a title or some text.")
    content["slides"] = slides
    content["title"] = next((s["title"] for s in slides if s["kind"] == "title"), content["title"])
    lecture.title = content["title"][:120]
    gen.recompute(content, (lecture.outline or {}).get("material") or [], lecture.language, lecture.duration_minutes)
    _save_content(db, lecture, content)
    return _detail(lecture)


@router.post("/{lecture_id}/slides/{slide_id}/improve")
def improve(
    lecture_id: uuid.UUID, slide_id: str, payload: ImproveSlideRequest,
    current_user: User = Depends(require_teacher), db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    lecture = _get_owned(db, lecture_id, current_user.id)
    content = dict(_require_ready(lecture))
    index = next((i for i, s in enumerate(content["slides"]) if s["id"] == slide_id), None)
    if index is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Slide not found. Save your changes and try again.")
    try:
        new = gen.improve_slide(
            content["slides"][index], payload.action, lecture.outline or {}, title=lecture.title,
            level=lecture.level, language=lecture.language, user_id=current_user.id,
        )
    except gen.LectureError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    content["slides"] = [*content["slides"][:index], new, *content["slides"][index + 1 :]]
    gen.recompute(content, (lecture.outline or {}).get("material") or [], lecture.language, lecture.duration_minutes)
    _save_content(db, lecture, content)
    return _detail(lecture)


@router.post("/{lecture_id}/refresh-quiz")
def refresh_quiz(
    lecture_id: uuid.UUID, current_user: User = Depends(require_teacher), db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    lecture = _get_owned(db, lecture_id, current_user.id)
    content = dict(_require_ready(lecture))
    try:
        content = gen.refresh_wrap_up(
            content, lecture.outline or {"material": []}, level=lecture.level, language=lecture.language,
            duration=lecture.duration_minutes, user_id=current_user.id,
        )
    except gen.LectureError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    _save_content(db, lecture, content)
    return _detail(lecture)


EXPORTS = {
    "pptx": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", "pptx", ""),
    "teacher-pack": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx", "_teacher_pack"),
    "handout": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx", "_student_handout"),
}


@router.get("/{lecture_id}/export/{kind}")
def export(
    lecture_id: uuid.UUID, kind: str, animate: bool = True,
    current_user: User = Depends(require_teacher), db: Session = Depends(get_db),
):
    if kind not in EXPORTS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown download.")
    lecture = _get_owned(db, lecture_id, current_user.id)
    content = _require_ready(lecture)
    meta = {
        "title": lecture.title, "subject": lecture.subject, "level_label": gen.LEVEL_NAMES.get(lecture.level, lecture.level),
        "duration": lecture.duration_minutes, "language": lecture.language, "animate": animate,
    }
    if kind == "pptx":
        data = build_pptx(content, meta)
    elif kind == "teacher-pack":
        data = build_teacher_pack_docx(content, meta)
    else:
        data = build_handout_docx(content, meta)
    media, ext, suffix = EXPORTS[kind]
    return Response(
        content=data, media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{_safe_filename(lecture.title)}{suffix}.{ext}"'},
    )


@router.delete("/{lecture_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lecture(
    lecture_id: uuid.UUID, current_user: User = Depends(require_teacher), db: Session = Depends(get_db),
    _: None = Depends(block_if_impersonating),
):
    lecture = _get_owned(db, lecture_id, current_user.id)
    db.delete(lecture)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
