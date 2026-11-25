"""Saved voices: a user can keep several voice samples and choose which one reads answers.

Files live at storage/<user_id>/voices/<sample_id>.wav, with a copy in object storage (when
configured) so they survive a wiped host disk. The user's selected voice is
users.active_voice_sample_id; users.cloned_voice_sample_hash mirrors its hash so the older
single-sample code paths (has_voice_sample, pre-generation, the mobile app's endpoints) keep
working unchanged.
"""
import hashlib
import shutil
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.documents.object_storage import delete_file, download_file, upload_file
from app.models import User, VoiceSample

MAX_VOICES_PER_USER = 5
DEFAULT_VOICE_NAME = "My Voice"


def voices_dir(user_id: uuid.UUID) -> Path:
    path = Path(settings.STORAGE_PATH) / str(user_id) / "voices"
    path.mkdir(parents=True, exist_ok=True)
    return path


def voice_file(sample: VoiceSample) -> Path:
    return voices_dir(sample.user_id) / f"{sample.id}.wav"


def _backup_key(sample: VoiceSample) -> str:
    return f"{sample.user_id}/voices/{sample.id}.wav"


def legacy_sample_path(user_id: uuid.UUID) -> Path:
    """Where the single sample lived before users could keep several."""
    return Path(settings.STORAGE_PATH) / str(user_id) / "voice_sample.wav"


def read_voice(sample: VoiceSample) -> bytes | None:
    """The sample's WAV bytes, restored from object storage if the local copy is gone."""
    path = voice_file(sample)
    if not path.is_file() and not download_file(_backup_key(sample), path):
        return None
    return path.read_bytes()


def list_voices(db: Session, user: User) -> list[VoiceSample]:
    migrate_legacy_sample(db, user)
    return (
        db.query(VoiceSample)
        .filter(VoiceSample.user_id == user.id)
        .order_by(VoiceSample.created_at.asc())
        .all()
    )


def get_voice(db: Session, user: User, sample_id: uuid.UUID | str | None) -> VoiceSample | None:
    if not sample_id:
        return None
    try:
        sid = sample_id if isinstance(sample_id, uuid.UUID) else uuid.UUID(str(sample_id))
    except ValueError:
        return None
    return db.query(VoiceSample).filter(VoiceSample.id == sid, VoiceSample.user_id == user.id).first()


def active_voice(db: Session, user: User) -> VoiceSample | None:
    migrate_legacy_sample(db, user)
    return get_voice(db, user, user.active_voice_sample_id)


def set_active(user: User, sample: VoiceSample | None) -> None:
    user.active_voice_sample_id = sample.id if sample else None
    user.cloned_voice_sample_hash = sample.sample_hash if sample else None


def add_voice(db: Session, user: User, content: bytes, name: str, duration: float | None) -> VoiceSample:
    """Save a new voice. The first one becomes the selected voice. Caller checks the limit."""
    sample = VoiceSample(
        user_id=user.id,
        name=(name.strip() or DEFAULT_VOICE_NAME)[:60],
        sample_hash=hashlib.sha256(content).hexdigest(),
        duration_seconds=duration,
    )
    db.add(sample)
    db.flush()
    path = voice_file(sample)
    path.write_bytes(content)
    upload_file(_backup_key(sample), path)
    if not user.active_voice_sample_id:
        set_active(user, sample)
    db.commit()
    db.refresh(sample)
    return sample


def replace_voice_audio(db: Session, sample: VoiceSample, user: User, content: bytes, duration: float | None) -> None:
    path = voice_file(sample)
    path.write_bytes(content)
    upload_file(_backup_key(sample), path)
    sample.sample_hash = hashlib.sha256(content).hexdigest()
    sample.duration_seconds = duration
    if user.active_voice_sample_id == sample.id:
        user.cloned_voice_sample_hash = sample.sample_hash
    db.commit()


def delete_voice(db: Session, user: User, sample: VoiceSample) -> None:
    """Delete one voice; if it was selected, the most recent remaining voice is selected."""
    was_active = user.active_voice_sample_id == sample.id
    voice_file(sample).unlink(missing_ok=True)
    delete_file(_backup_key(sample))
    db.delete(sample)
    db.flush()
    if was_active:
        remaining = (
            db.query(VoiceSample)
            .filter(VoiceSample.user_id == user.id)
            .order_by(VoiceSample.created_at.desc())
            .first()
        )
        set_active(user, remaining)
    db.commit()


def migrate_legacy_sample(db: Session, user: User) -> None:
    """Move a pre-existing single sample into the saved-voices list, once."""
    if user.active_voice_sample_id or not user.cloned_voice_sample_hash:
        return
    if db.query(VoiceSample.id).filter(VoiceSample.user_id == user.id).first():
        return
    legacy = legacy_sample_path(user.id)
    if not legacy.is_file():
        return
    content = legacy.read_bytes()
    sample = VoiceSample(
        user_id=user.id, name=DEFAULT_VOICE_NAME, sample_hash=hashlib.sha256(content).hexdigest()
    )
    db.add(sample)
    db.flush()
    shutil.copyfile(legacy, voice_file(sample))
    upload_file(_backup_key(sample), voice_file(sample))
    set_active(user, sample)
    db.commit()
