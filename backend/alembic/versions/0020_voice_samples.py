"""Several saved voices per user.

voice_samples                 one row per saved voice (name, sha256 of the WAV, duration)
users.active_voice_sample_id  the saved voice "My Voice" reads with by default

Purely additive. Existing single samples are moved into voice_samples the first time their
owner opens the voice list (app/voice/samples.py), since the files live on disk.

Revision ID: 0020_voice_samples
Revises: 0019_reader_feedback
Create Date: 2026-11-24
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0020_voice_samples"
down_revision = "0019_reader_feedback"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "voice_samples",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("sample_hash", sa.String(), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_voice_samples_user_id", "voice_samples", ["user_id"])
    op.add_column(
        "users",
        sa.Column(
            "active_voice_sample_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("voice_samples.id", ondelete="SET NULL", name="fk_users_active_voice_sample"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_constraint("fk_users_active_voice_sample", "users", type_="foreignkey")
    op.drop_column("users", "active_voice_sample_id")
    op.drop_index("ix_voice_samples_user_id", table_name="voice_samples")
    op.drop_table("voice_samples")
