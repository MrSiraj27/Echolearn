import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class LectureStatus(str, enum.Enum):
    drafting = "drafting"  # reading the material and planning the outline
    outline_ready = "outline_ready"  # waiting for the teacher to approve the outline
    building = "building"  # writing the slides, quiz, homework
    ready = "ready"
    failed = "failed"


class Lecture(Base):
    """A teacher's lecture built from their own material (Lecture Studio).

    Two stages, so the teacher stays in control: first an outline the teacher edits and
    approves, then the slides with teaching notes, a lesson plan, a quiz, homework and a
    student handout. Source documents are a JSON list (no FK), like revision sheets, so
    deleting a document never destroys a lecture.

    `outline` holds the approved plan plus the source excerpts it was planned from (so the
    slides, the source check and later one-slide fixes all use the same material).
    `content` holds everything built from it (see app/rag/lecture_generator.py)."""

    __tablename__ = "lectures"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String, nullable=False)
    subject: Mapped[str | None] = mapped_column(String, nullable=True)
    level: Mapped[str] = mapped_column(String, nullable=False, default="secondary")
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=45)
    # "en" | "ur" | "roman_ur"
    language: Mapped[str] = mapped_column(String, nullable=False, default="en")
    topics: Mapped[list | None] = mapped_column(JSON, nullable=True)
    document_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    outline: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    content: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[LectureStatus] = mapped_column(
        Enum(LectureStatus, name="lecture_status"), default=LectureStatus.drafting, nullable=False
    )
    progress: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    progress_label: Mapped[str | None] = mapped_column(String, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )
