from pydantic import BaseModel, field_validator

MAX_TEXT_LENGTH = 5000


class SpeakRequest(BaseModel):
    text: str
    message_id: str | None = None
    voice_id: str | None = None
    # Set by "Read page": every part of one page read shares this key and the read counts as a
    # single text-to-speech use (see routes.py).
    read_key: str | None = None

    @field_validator("text")
    @classmethod
    def text_not_too_long(cls, v: str) -> str:
        if len(v) > MAX_TEXT_LENGTH:
            raise ValueError(f"Text must be at most {MAX_TEXT_LENGTH} characters.")
        return v


class VoiceOption(BaseModel):
    id: str
    label: str
