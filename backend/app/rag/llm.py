import logging
import re
import time

from groq import Groq, RateLimitError
import google.generativeai as genai

from app.admin.api_logging import log_api_call
from app.core.config import settings

logger = logging.getLogger(__name__)

_groq_client: Groq | None = None


def get_groq_client() -> Groq:
    global _groq_client
    if _groq_client is None:
        _groq_client = Groq(api_key=settings.GROQ_API_KEY, timeout=45.0, max_retries=1)
    return _groq_client


def _groq_chat(model: str, messages: list[dict], temperature: float = 0.2, extra: dict | None = None) -> str:
    client = get_groq_client()
    response = client.chat.completions.create(model=model, messages=messages, temperature=temperature, **(extra or {}))
    return response.choices[0].message.content or ""


def _gemini_chat(messages: list[dict], model: str = "gemini-2.5-flash") -> str:
    genai.configure(api_key=settings.GEMINI_API_KEY)
    gemini_model = genai.GenerativeModel(model)

    # Flatten to a single prompt — Gemini's chat API differs enough from OpenAI-style
    # messages that a plain concatenation is the simplest reliable fallback here.
    prompt_parts = []
    for m in messages:
        role = m["role"]
        prompt_parts.append(f"[{role.upper()}]\n{m['content']}")
    prompt = "\n\n".join(prompt_parts)

    # Without a timeout a hung call blocks the caller (e.g. document processing) forever.
    response = gemini_model.generate_content(prompt, request_options={"timeout": 60})
    return response.text or ""


class LLMBusyError(RuntimeError):
    """Every provider is rate-limited right now. The request itself was fine: try again shortly."""

    USER_MESSAGE = "The AI service is busy right now (free-plan rate limit). Please try again in a minute."


# Groq's free tier allows a few thousand tokens per minute. When it says "try again in 9.4s",
# waiting that long and retrying is far better than failing, especially for background jobs
# (practice papers, revision sheets) that make several large calls in a row.
RATE_LIMIT_RETRIES = 2
RATE_LIMIT_MAX_WAIT_SECONDS = 25.0
_RETRY_AFTER = re.compile(r"try again in (?:(\d+)m)?([\d.]+)s", re.IGNORECASE)


def _rate_limit_wait(exc: Exception) -> float | None:
    """Seconds Groq asked us to wait, if this is a rate-limit error with a short wait."""
    if not isinstance(exc, RateLimitError):
        return None
    m = _RETRY_AFTER.search(str(exc))
    wait = (int(m.group(1) or 0) * 60 + float(m.group(2))) if m else 10.0
    return wait + 0.5 if wait <= RATE_LIMIT_MAX_WAIT_SECONDS else None


def _is_rate_limit(exc: BaseException) -> bool:
    text = f"{type(exc).__name__} {exc}".lower()
    return isinstance(exc, RateLimitError) or "429" in text or "resource_exhausted" in text or "quota" in text


def chat_completion(
    messages: list[dict],
    model: str = "openai/gpt-oss-120b",
    temperature: float = 0.2,
    purpose: str = "llm",
    user_id=None,
    groq_extra: dict | None = None,
) -> str:
    """Call Groq (waiting and retrying briefly when it is rate-limited); on failure, try Gemini.
    Raises LLMBusyError when both providers are rate-limited.

    `groq_extra` passes extra Groq-only request options, e.g. {"reasoning_effort": "low"} for
    the gpt-oss reasoning models, which otherwise can spend their whole token budget "thinking"
    on a large prompt and return an empty answer. (Ignored by the Gemini fallback.)"""
    groq_error: Exception | None = None
    for attempt in range(RATE_LIMIT_RETRIES + 1):
        try:
            with log_api_call("groq", purpose, user_id=user_id):
                reply = _groq_chat(model, messages, temperature, groq_extra)
                if not reply.strip():
                    raise RuntimeError("Groq returned an empty reply")  # fall through to the fallback
                return reply
        except Exception as exc:
            groq_error = exc
            wait = _rate_limit_wait(exc)
            if wait is None or attempt == RATE_LIMIT_RETRIES:
                break
            logger.info("Groq rate-limited (%s); waiting %.1fs before retrying", purpose, wait)
            time.sleep(wait)
    logger.warning("Groq call failed, falling back to Gemini", exc_info=groq_error)
    try:
        with log_api_call("gemini", purpose, user_id=user_id):
            return _gemini_chat(messages)
    except Exception as exc:
        logger.exception("Gemini fallback also failed")
        if groq_error is not None and _is_rate_limit(groq_error) and _is_rate_limit(exc):
            raise LLMBusyError(LLMBusyError.USER_MESSAGE) from exc
        raise
