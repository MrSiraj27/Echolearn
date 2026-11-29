"""Lecture Studio for teachers: the lectures table and the teacher flag on users.

Purely additive. users.is_teacher turns the Lecture Studio on for that account; lectures
holds each lecture's outline and built content as JSON.

Revision ID: 0021_lectures
Revises: 0020_voice_samples
Create Date: 2026-11-29
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0021_lectures"
down_revision = "0020_voice_samples"
branch_labels = None
depends_on = None

STATUSES = ("drafting", "outline_ready", "building", "ready", "failed")


def upgrade() -> None:
    op.add_column("users", sa.Column("is_teacher", sa.Boolean(), nullable=False, server_default=sa.text("false")))

    postgresql.ENUM(*STATUSES, name="lecture_status").create(op.get_bind(), checkfirst=True)
    op.create_table(
        "lectures",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("subject", sa.String(), nullable=True),
        sa.Column("level", sa.String(), nullable=False, server_default="secondary"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="45"),
        sa.Column("language", sa.String(), nullable=False, server_default="en"),
        sa.Column("topics", sa.JSON(), nullable=True),
        sa.Column("document_ids", sa.JSON(), nullable=False),
        sa.Column("outline", sa.JSON(), nullable=True),
        sa.Column("content", sa.JSON(), nullable=True),
        sa.Column("status", postgresql.ENUM(*STATUSES, name="lecture_status", create_type=False), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("progress_label", sa.String(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_lectures_user_id", "lectures", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_lectures_user_id", table_name="lectures")
    op.drop_table("lectures")
    postgresql.ENUM(name="lecture_status").drop(op.get_bind(), checkfirst=True)
    op.drop_column("users", "is_teacher")
