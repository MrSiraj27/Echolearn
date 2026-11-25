from datetime import datetime

from pydantic import BaseModel

TEXT_HARD_CAP = 800


class CloneRequestBody(BaseModel):
    message_id: str
    # A specific saved voice for this reading; the user's selected voice when omitted.
    voice_sample_id: str | None = None


class CloneRequestResponse(BaseModel):
    status: str  # "done" | "queued"
    job_id: str | None = None
    audio_url: str | None = None
    truncated: bool = False


class CloneStatusResponse(BaseModel):
    status: str  # "queued" | "processing" | "done" | "failed"
    audio_url: str | None = None
    error_message: str | None = None


class PregenerateBody(BaseModel):
    enabled: bool


class SampleInfoResponse(BaseModel):
    has_sample: bool
    pregenerate: bool = False


class VoiceSampleOut(BaseModel):
    id: str
    name: str
    duration_seconds: float | None = None
    created_at: datetime | None = None
    is_active: bool = False


class VoiceSampleUpdate(BaseModel):
    name: str | None = None
    active: bool | None = None
