"""Lecture Studio: turn a teacher's own material into a ready-to-teach lecture.

Two stages, so the teacher stays in control of what is taught:

  1. plan    - sample excerpts across the selected documents (plus the teacher's focus
               topics) and ask the main model for an outline: title, objectives, an opening
               question and sections, each tied to the excerpts it is taught from.
               The teacher edits and approves this outline.
  2. build   - per section, write slides (concept / example / diagram / quick check) with
               teacher notes (what to say, minutes, likely student questions), then one call
               for the summary, a class quiz and homework with a marking guide.

Everything else is computed, not generated, so it cannot drift from the slides:
  - the source check (are a slide's numbers and wording really in the material?),
  - the minute-by-minute lesson plan (from each slide's minutes, scaled to the lecture),
  - the student handout (objectives, key points, key terms, takeaways).

Every model call goes through chat_completion (waits and retries when the free tier is
rate-limited, then falls back to Gemini).
"""

import json
import logging
import re
import uuid
from collections.abc import Callable

from app.core.languages import Language
from app.practice.json_utils import extract_json
from app.rag import language_explainer as lang
from app.rag import lecture_diagrams as diagrams
from app.rag.llm import LLMBusyError, chat_completion
from app.rag.revision_sheet import _clean, _fmt_time, _numbers, _sample_evenly
from app.rag.vectorstore import get_all_chunks, search_multi_document

logger = logging.getLogger(__name__)

MODEL = "openai/gpt-oss-120b"
LOW_EFFORT = {"reasoning_effort": "low"}

LEVELS = {
    "primary": "primary school (ages 6-10)",
    "middle": "middle school (ages 11-13)",
    "secondary": "secondary school (Matric / O level)",
    "intermediate": "intermediate (FSc / A level)",
    "university": "university",
    "professional": "professional training",
}
LEVEL_NAMES = {
    "primary": "Primary", "middle": "Middle school", "secondary": "Secondary (Matric / O level)",
    "intermediate": "Intermediate (FSc / A level)", "university": "University", "professional": "Professional training",
}
LANGUAGES = ("en", "ur", "roman_ur")
DURATIONS = (30, 45, 60, 90)

CHUNK_CHARS = 1100
OUTLINE_EXCERPT_CHARS = 420
SECTION_MATERIAL_CHARS = 5500
INTRO_MINUTES = 4  # title, objectives, opening question
CLOSING_MINUTES = 5  # common mistakes, summary, homework
QUIZ_MINUTES = 5  # the class quiz from the teacher pack (lectures of 45 minutes or more)
MAX_SECTIONS = 8
MAX_SLIDES = 80

SLIDE_KINDS = {"title", "objectives", "hook", "concept", "example", "diagram", "check", "mistakes", "summary", "homework"}
# Slides made of the lecture's own framing (not facts from the material) are not source-checked.
UNCHECKED_KINDS = {"title", "objectives", "hook", "summary", "homework"}

LABELS = {
    "en": {
        "objectives": "Learning objectives", "hook": "Let's think", "mistakes": "Common mistakes",
        "summary": "Summary", "homework": "Homework", "check": "Quick check", "marks": "marks",
        "intro": "Introduction", "wrap": "Wrap-up", "quiz": "Class quiz",
    },
    "ur": {
        "objectives": "سبق کے مقاصد", "hook": "آئیے سوچیں", "mistakes": "عام غلطیاں",
        "summary": "خلاصہ", "homework": "ہوم ورک", "check": "فوری سوال", "marks": "نمبر",
        "intro": "تعارف", "wrap": "اختتام", "quiz": "کلاس کوئز",
    },
    "roman_ur": {
        "objectives": "Sabaq ke maqasid", "hook": "Aaiye sochein", "mistakes": "Aam ghaltiyan",
        "summary": "Khulasa", "homework": "Homework", "check": "Fori sawal", "marks": "number",
        "intro": "Taaruf", "wrap": "Ikhtitam", "quiz": "Class quiz",
    },
}


class LectureError(Exception):
    """A failure with a message that is safe to show the teacher."""


# ------------------------------------------------------------------ helpers


def level_label(level: str) -> str:
    return LEVELS.get(level, LEVELS["secondary"])


def section_count(duration: int) -> int:
    return max(3, min(MAX_SECTIONS, round(duration / 12)))


def teaching_minutes(duration: int) -> int:
    quiz = QUIZ_MINUTES if duration >= 45 else 0
    return max(duration - INTRO_MINUTES - CLOSING_MINUTES - quiz, 10)


def quiz_count(duration: int) -> int:
    return 5 if duration <= 45 else 8 if duration <= 60 else 10


def _language_rule(language: str) -> str:
    if language == "ur":
        return "Write ALL text values in Urdu. " + lang.URDU_SCRIPT_RULES + " Never use Hindi (Devanagari) letters."
    if language == "roman_ur":
        return "Write ALL text values in Roman Urdu. " + lang.ROMAN_URDU_SCRIPT_RULES
    return "Write in clear, simple English."


def _strings(value) -> list[str]:
    """Every string inside a JSON value (for the script check)."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for k, v in value.items() if k not in ("kind", "type", "source_ids", "id") for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return []


_ODD_CHARS = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u00a0": " ", "\u202f": " ", "\u200b": ""})


def _text(value, limit: int) -> str:
    """Model text made fit for a slide: one line, no Markdown marks, plain hyphens and spaces."""
    text = _clean(str(value or "").translate(_ODD_CHARS).replace("**", "").replace("`", ""))
    text = re.sub(r"(?<![\w*])\*(\S[^*]*?)\*(?![\w*])", lambda m: m.group(1), text)  # *emphasis*
    return re.sub(r"^[-*\u2022]\s+", "", text)[:limit]


def _call_json(prompt: str, user_id: uuid.UUID, language: str, temperature: float = 0.3) -> dict | None:
    """One model call that must return a JSON object, retried once when the JSON is broken
    or the writing is in the wrong script. Raises LectureError when the AI service is busy."""
    extra = ""
    for attempt in range(2):
        try:
            raw = chat_completion(
                [{"role": "user", "content": prompt + extra}],
                model=MODEL, temperature=temperature, purpose="lecture", user_id=user_id, groq_extra=LOW_EFFORT,
            )
        except LLMBusyError as exc:
            raise LectureError(LLMBusyError.USER_MESSAGE) from exc
        except Exception:
            logger.warning("Lecture model call failed (attempt %d)", attempt + 1, exc_info=True)
            continue
        data = extract_json(raw)
        if not data:
            extra = "\n\nIMPORTANT: your previous reply was not valid JSON. Return ONLY one JSON object."
            continue
        if language != "en":
            problem = lang._script_problem(Language(language), " ".join(_strings(data)))
            if problem and attempt == 0:
                extra = f"\n\nIMPORTANT: a previous attempt was rejected because {problem}. Follow the language rule exactly."
                continue
        return data
    return None


# ------------------------------------------------------------------ 1. material


def gather_material(
    user_id: uuid.UUID, document_ids: list[uuid.UUID], doc_names: dict[str, str], topics: list[str], duration: int
) -> list[dict]:
    """Excerpts spread evenly across every selected document, with the teacher's focus
    topics first. Each keeps its file and page (or time in a recording)."""
    limit = {30: 20, 45: 26, 60: 32, 90: 40}.get(duration, 28)
    selected: list[dict] = []
    seen: set[tuple[str, str]] = set()

    def add(chunk: dict) -> None:
        meta = chunk["metadata"]
        text = _clean(chunk["text"])
        if len(text) < 60:
            return
        doc_id = str(meta.get("document_id"))
        key = (doc_id, text[:80])
        if key in seen:
            return
        seen.add(key)
        page, t = meta.get("page_number"), meta.get("start_time_seconds")
        selected.append({
            "id": "", "text": text[:CHUNK_CHARS], "doc_id": doc_id,
            "filename": meta.get("filename") or doc_names.get(doc_id, ""),
            "page": page, "time": t,
            "ref": _fmt_time(t) if t is not None else (f"p.{page}" if page is not None else ""),
        })

    for topic in topics:
        try:
            for chunk in search_multi_document(topic, user_id, document_ids, top_k=4, per_doc_k=2):
                add(chunk)
        except Exception:
            logger.warning("Topic retrieval failed for %r", topic, exc_info=True)

    remaining = max(limit - len(selected), 0)
    per_doc = max(remaining // max(len(document_ids), 1), 1)
    for doc_id in document_ids:
        try:
            chunks = get_all_chunks(doc_id)
        except Exception:
            logger.warning("Could not read chunks for document %s", doc_id, exc_info=True)
            continue
        for chunk in _sample_evenly(chunks, per_doc):
            add(chunk)

    if not selected:
        raise LectureError("We couldn't read any text from the selected material.")
    selected = selected[: max(limit, len(topics) * 6)]
    for i, chunk in enumerate(selected, start=1):
        chunk["id"] = f"m{i}"
    return selected


def _excerpts(chunks: list[dict], chars: int) -> str:
    return "\n\n".join(
        f"[{c['id']}] ({c['filename']} {c['ref']})\n{c['text'][:chars]}" for c in chunks
    )


# ------------------------------------------------------------------ 2. outline

OUTLINE_PROMPT = """You are an experienced teacher of {level} students planning a {minutes}-minute lecture{subject}.
The lecture must teach ONLY what is in the teacher's material below. Each excerpt starts with an id like [m3].
{focus}
MATERIAL:
{excerpts}

Plan the lecture as {sections} sections in a sensible teaching order (simple ideas before the ideas that build on them).
Return ONLY a JSON object:
{{"title": "short lecture title",
  "objectives": ["3 to 5 learning objectives, each starting with a verb such as Explain, Describe, Calculate"],
  "hook": "one interesting opening question to ask the class, answerable from the material",
  "intro_notes": {{"welcome": "2 or 3 sentences the teacher says to open the lecture",
                   "objectives": "2 or 3 sentences introducing the objectives",
                   "hook": "how to run the opening question: what to ask, and a good answer to listen for"}},
  "sections": [{{"title": "...", "points": ["2 to 4 key points this section teaches"], "minutes": 8, "source_ids": ["m1", "m4"]}}]}}
Rules:
- Section minutes add up to about {teach_minutes}.
- source_ids: the excerpts each section is taught from (1 to 6 ids, only ids shown above).
- {language_rule}"""


def _clean_outline(data: dict, material_ids: set[str], duration: int) -> dict:
    sections = []
    for raw in (data.get("sections") or [])[:MAX_SECTIONS]:
        if not isinstance(raw, dict) or not _clean(raw.get("title")):
            continue
        sections.append({
            "id": uuid.uuid4().hex[:8],
            "title": _text(raw.get("title"), 90),
            "points": [_text(p, 160) for p in (raw.get("points") or []) if _clean(p)][:5],
            "minutes": _int(raw.get("minutes"), 8, 2, 40),
            "source_ids": [s for s in (raw.get("source_ids") or []) if s in material_ids][:6],
        })
    if not sections:
        raise LectureError("The AI couldn't plan a lecture from this material. Try different material or a focus topic.")
    notes = data.get("intro_notes") if isinstance(data.get("intro_notes"), dict) else {}
    outline = {
        "title": _text(data.get("title"), 100),
        "objectives": [_text(o, 160) for o in (data.get("objectives") or []) if _clean(o)][:5],
        "hook": _text(data.get("hook"), 240),
        "intro_notes": {k: _text(notes.get(k), 700) for k in ("welcome", "objectives", "hook")},
        "sections": sections,
    }
    _fit_minutes(outline["sections"], teaching_minutes(duration))
    return outline


def _int(value, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(round(float(value)))))
    except (TypeError, ValueError):
        return default


def _fit_minutes(sections: list[dict], total: int) -> None:
    """Scale section minutes so they add up to the teaching time."""
    current = sum(s["minutes"] for s in sections) or 1
    for s in sections:
        s["minutes"] = max(2, round(s["minutes"] * total / current))
    diff = total - sum(s["minutes"] for s in sections)
    if sections and diff:
        biggest = max(sections, key=lambda s: s["minutes"])
        biggest["minutes"] = max(2, biggest["minutes"] + diff)


def plan_outline(
    user_id: uuid.UUID,
    document_ids: list[uuid.UUID],
    doc_names: dict[str, str],
    *,
    subject: str | None,
    level: str,
    duration: int,
    language: str,
    topics: list[str],
    progress: Callable[[int, str], None] = lambda p, label: None,
) -> dict:
    progress(10, "Reading your material")
    material = gather_material(user_id, document_ids, doc_names, topics, duration)
    progress(35, "Planning the lecture")
    focus = f"\nThe teacher wants the lecture to focus on: {', '.join(topics)}.\n" if topics else ""
    prompt = OUTLINE_PROMPT.format(
        level=level_label(level), minutes=duration, subject=f" on {subject}" if subject else "",
        focus=focus, excerpts=_excerpts(material, OUTLINE_EXCERPT_CHARS), sections=section_count(duration),
        teach_minutes=teaching_minutes(duration), language_rule=_language_rule(language),
    )
    data = _call_json(prompt, user_id, language)
    if not data:
        raise LectureError("The AI couldn't plan this lecture right now. Please try again.")
    outline = _clean_outline(data, {m["id"] for m in material}, duration)
    outline["material"] = material
    return outline


# ------------------------------------------------------------------ 3. slides

SECTION_PROMPT = """You are an experienced teacher of {level} students writing the slides for one part of a lecture.
Lecture: "{title}". This part: "{section}" ({minutes} minutes).
It should teach: {points}

MATERIAL for this part (each excerpt starts with its id):
{excerpts}

Write {low} to {high} slides for this part, in teaching order. Slide kinds:
- "concept": explains one idea in 2 to 5 short bullets (at most 14 words each).
- "example": a worked or real-life example that makes the idea concrete. "bullets" are the steps; "example" is a short scenario (2 to 4 sentences).
- "diagram": a picture of the idea's structure, with a "diagram" field (types below). "bullets" may hold one short caption line or be empty.
- "check": one quick multiple-choice question for the class: "check": {{"question": "...", "options": ["four options"], "answer_index": 0, "explanation": "one sentence"}}. Exactly one option is true; the others must be clearly wrong.
Use at least one "concept" and end with exactly one "check". Use "example" only when the material supports it.
Students understand structure faster from a picture, so whenever an idea in this part IS a process, cycle, sequence, comparison, classification, set of parts, cause and effect, or set of numbers, explain it with a "diagram" slide instead of bullets (usually one diagram per part, two if the part has two such ideas). Never force a diagram on an idea that has no such structure.

{diagrams}

Every slide has:
- "notes": {{"say": "what the teacher says while showing this slide, 60 to 140 words, plain spoken language for these students, with a simple analogy where it helps. For a diagram, walk through it in the order it appears: say what to point at first, then next", "minutes": whole minutes to spend, "questions": [{{"q": "a question students may ask", "a": "a short answer"}}] (1 or 2)}}
- "source_ids": the excerpt ids this slide's facts come from.

Also give "mistakes": 1 or 2 misconceptions students often have about this part, each {{"mistake": "...", "fix": "..."}}, and "terms": key terms from this part, each {{"term": "...", "meaning": "at most 15 words"}}.

Return ONLY JSON: {{"slides": [{{"kind": "...", "title": "...", "bullets": ["..."], "notes": {{...}}, "source_ids": ["..."]}}], "mistakes": [...], "terms": [...]}}
Rules:
- Facts, numbers, formulas and definitions must come from the MATERIAL. Never add facts that are not in it. Examples and analogies may be made up, but must not contradict the material.
- Slide minutes add up to about {minutes}.
- Simple words and short sentences for {level} students.
- {language_rule}"""


def _clean_diagram(raw) -> dict | None:
    return diagrams.clean(raw, _text)


def _clean_check(raw) -> dict | None:
    if not isinstance(raw, dict) or not _clean(raw.get("question")):
        return None
    options = [_text(o, 140) for o in (raw.get("options") or []) if _clean(o)][:5]
    index = raw.get("answer_index")
    if len(options) < 2 or not isinstance(index, int) or not 0 <= index < len(options):
        return None
    return {
        "question": _text(raw.get("question"), 240), "options": options, "answer_index": index,
        "explanation": _text(raw.get("explanation"), 300),
    }


def _clean_notes(raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    questions = [
        {"q": _text(q.get("q"), 200), "a": _text(q.get("a"), 400)}
        for q in (raw.get("questions") or [])
        if isinstance(q, dict) and _clean(q.get("q")) and _clean(q.get("a"))
    ][:3]
    return {"say": _text(raw.get("say"), 1500), "minutes": _int(raw.get("minutes"), 2, 1, 20), "questions": questions}


def clean_slide(raw, material: dict[str, dict], default_kind: str = "concept", keep_id: str | None = None) -> dict | None:
    """A model-written (or teacher-edited) slide reduced to the known fields, or None if unusable."""
    if not isinstance(raw, dict):
        return None
    kind = raw.get("kind") if raw.get("kind") in SLIDE_KINDS else default_kind
    slide = {
        "id": keep_id or _text(raw.get("id"), 16) or uuid.uuid4().hex[:8],
        "kind": kind,
        "title": _text(raw.get("title"), 100),
        "bullets": [_text(b, 200) for b in (raw.get("bullets") or []) if _clean(b)][:7],
        "notes": _clean_notes(raw.get("notes")),
        "source_ids": [s for s in (raw.get("source_ids") or []) if s in material][:12],
        "section": _text(raw.get("section"), 90),
    }
    for key in ("subtitle", "example"):
        if _clean(raw.get(key)):
            slide[key] = _text(raw.get(key), 700)
    if kind == "diagram":
        diagram = _clean_diagram(raw.get("diagram"))
        if diagram:
            slide["diagram"] = diagram
        else:
            slide["kind"] = "concept"
    if kind == "check":
        check = _clean_check(raw.get("check"))
        if not check:
            return None
        slide["check"] = check
    if isinstance(raw.get("check_result"), dict) and raw["check_result"].get("dismissed"):
        slide["check_result"] = {"dismissed": True}
    if not slide["title"] and kind not in ("check",):
        if not slide["bullets"]:
            return None
        slide["title"] = slide["bullets"][0][:60]
    return slide


def _section_material(section: dict, material: list[dict], user_id: uuid.UUID, document_ids: list[uuid.UUID]) -> list[dict]:
    """The excerpts a section is taught from. Sections the teacher added (or with too few
    linked excerpts) get more by searching the material for the section's title and points;
    new excerpts are appended to `material` so later fixes and checks can use them."""
    by_id = {m["id"]: m for m in material}
    chosen = [by_id[s] for s in section.get("source_ids", []) if s in by_id]
    if not section.get("searched"):
        section["searched"] = True
        query = " ".join([section["title"], *section.get("points", [])])[:300]
        try:
            hits = search_multi_document(query, user_id, document_ids, top_k=4, per_doc_k=3)
        except Exception:
            logger.warning("Section retrieval failed for %r", section["title"], exc_info=True)
            hits = []
        for chunk in hits:
            text = _clean(chunk["text"])
            meta = chunk["metadata"]
            existing = next((m for m in material if m["text"][:80] == text[:80]), None)
            if existing is None:
                page, t = meta.get("page_number"), meta.get("start_time_seconds")
                existing = {
                    "id": f"m{len(material) + 1}", "text": text[:CHUNK_CHARS], "doc_id": str(meta.get("document_id")),
                    "filename": meta.get("filename") or "", "page": page, "time": t,
                    "ref": _fmt_time(t) if t is not None else (f"p.{page}" if page is not None else ""),
                }
                material.append(existing)
            if existing not in chosen:
                chosen.append(existing)
        section["source_ids"] = [c["id"] for c in chosen][:8]
    picked, used = [], 0
    for chunk in chosen:
        if picked and used + len(chunk["text"]) > SECTION_MATERIAL_CHARS:
            break
        picked.append(chunk)
        used += len(chunk["text"])
    return picked


def write_section(
    section: dict, outline: dict, *, title: str, level: str, language: str, user_id: uuid.UUID,
    document_ids: list[uuid.UUID],
) -> dict | None:
    material = outline["material"]
    chunks = _section_material(section, material, user_id, document_ids)
    if not chunks:
        return None
    by_id = {m["id"]: m for m in material}
    minutes = section["minutes"]
    low = max(2, min(4, minutes // 4))
    high = max(low + 1, min(6, minutes // 2))
    prompt = SECTION_PROMPT.format(
        level=level_label(level), title=title, section=section["title"], minutes=minutes,
        points="; ".join(section.get("points") or []) or section["title"], excerpts=_excerpts(chunks, CHUNK_CHARS),
        low=low, high=high, language_rule=_language_rule(language), diagrams=diagrams.GUIDE,
    )
    data = _call_json(prompt, user_id, language)
    if not data:
        return None
    slides = []
    for raw in data.get("slides") or []:
        slide = clean_slide(raw, by_id)
        if slide and not (slide["kind"] == "concept" and not slide["bullets"]):  # e.g. a broken diagram
            slide["section"] = section["title"]
            if not slide["source_ids"]:
                slide["source_ids"] = [c["id"] for c in chunks[:2]]
            slides.append(slide)
    if not slides:
        return None
    mistakes = [
        {"mistake": _text(m.get("mistake"), 200), "fix": _text(m.get("fix"), 240)}
        for m in (data.get("mistakes") or [])
        if isinstance(m, dict) and _clean(m.get("mistake")) and _clean(m.get("fix"))
    ][:2]
    terms = [
        {"term": _text(t.get("term"), 60), "meaning": _text(t.get("meaning"), 160)}
        for t in (data.get("terms") or [])
        if isinstance(t, dict) and _clean(t.get("term")) and _clean(t.get("meaning"))
    ][:6]
    return {"slides": slides, "mistakes": mistakes, "terms": terms, "source_ids": [c["id"] for c in chunks]}


# ------------------------------------------------------------------ 4. wrap-up, quiz, homework

FINAL_PROMPT = """You are an experienced teacher of {level} students finishing a lecture called "{title}".
These are the lecture's slides:
{slides}

Common mistakes covered: {mistakes}

Return ONLY JSON:
{{"takeaways": ["4 to 6 key takeaways, one sentence each"],
  "quiz": [{{"question": "...", "options": ["four options"], "answer_index": 0, "explanation": "one sentence", "slide": "title of the slide it tests"}}],
  "homework": [{{"task": "...", "marks": 5, "guide": "what a full-mark answer must include"}}],
  "notes": {{"mistakes": "2 or 3 sentences the teacher says about the common mistakes",
            "summary": "2 or 3 sentences the teacher says to sum up",
            "homework": "1 or 2 sentences the teacher says when setting the homework"}}}}
Rules:
- Exactly {quiz_count} quiz questions covering different slides. Each has exactly one true option and three clearly wrong ones (never two options that are both true). Mix easy and harder questions.
- {homework_count} homework tasks, from short recall to one that applies the ideas; their marks add up to {total_marks}.
- Only test what the slides teach.
- {language_rule}"""


def _slides_digest(slides: list[dict], limit: int = 6500) -> str:
    lines, used = [], 0
    for s in slides:
        if s["kind"] in ("title", "objectives", "hook", "check", "mistakes", "summary", "homework"):
            continue
        parts = [s["title"], *s.get("bullets", [])]
        if s.get("diagram"):
            parts += [f"{a}: {b}" if b else a for a, b in diagrams.lines(s["diagram"])]
        line = "- " + " | ".join(p for p in parts if p)
        if used + len(line) > limit:
            break
        lines.append(line)
        used += len(line)
    return "\n".join(lines)


def write_wrap_up(slides: list[dict], mistakes: list[dict], *, title: str, level: str, language: str, duration: int,
                  user_id: uuid.UUID) -> dict:
    homework_count = 2 if duration <= 45 else 3
    prompt = FINAL_PROMPT.format(
        level=level_label(level), title=title, slides=_slides_digest(slides),
        mistakes="; ".join(m["mistake"] for m in mistakes) or "none", quiz_count=quiz_count(duration),
        homework_count=homework_count, total_marks=homework_count * 5, language_rule=_language_rule(language),
    )
    data = _call_json(prompt, user_id, language) or {}
    quiz = []
    for q in data.get("quiz") or []:
        check = _clean_check(q)
        if check:
            check["slide"] = _text(q.get("slide"), 100)
            quiz.append(check)
    homework = [
        {"task": _text(h.get("task"), 400), "marks": _int(h.get("marks"), 5, 1, 50), "guide": _text(h.get("guide"), 600)}
        for h in (data.get("homework") or [])
        if isinstance(h, dict) and _clean(h.get("task"))
    ][:4]
    notes = data.get("notes") if isinstance(data.get("notes"), dict) else {}
    return {
        "takeaways": [_text(t, 220) for t in (data.get("takeaways") or []) if _clean(t)][:6],
        "quiz": quiz[:12],
        "homework": homework,
        "notes": {k: _text(notes.get(k), 600) for k in ("mistakes", "summary", "homework")},
    }


# ------------------------------------------------------------------ 5. computed parts

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]{3,}")
_NUM_RE = re.compile(r"\d+(?:\.\d+)?")
_DIGITS = str.maketrans("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669", "01234567890123456789")
_COMMON = frozenset(
    """this that these those with from have will would there their about which when what where while into
    more most than then them they your also each such only other some very just like make makes made used
    using uses because between after before every many much being been does done here over under same
    example examples step steps students student teacher think thing things called means mean show shows
    know known good better best first next last time times always never often help helps""".split()
)
# Share of a slide's content words that must appear in the teacher's material.
MIN_WORD_COVERAGE = 0.5
# Examples and quick checks may use made-up values (the prompt allows invented examples), so
# only "fact-like" numbers count there: decimals and numbers of 100 or more (years, statistics).
LENIENT_KINDS = {"example", "check", "mistakes"}


def _words(text: str) -> set[str]:
    return {w.lower()[:5] for w in _WORD_RE.findall(text) if w.lower() not in _COMMON}


def _fact_numbers(text: str, lenient: bool) -> set[str]:
    numbers = set(_NUM_RE.findall(text.translate(_DIGITS)))
    if lenient:
        return {n for n in numbers if "." in n or int(n) >= 100}
    return {n for n in numbers if "." in n or int(n) >= 10}


def _checked_text(slide: dict) -> str:
    parts = list(slide.get("bullets") or [])
    if slide.get("diagram"):
        parts.append(diagrams.text_of(slide["diagram"]))
    c = slide.get("check")
    if c:
        parts += [c["question"], c["options"][c["answer_index"]]]
    return " ".join(parts)


def check_slide(slide: dict, material: dict[str, dict], language: str, all_text: str = "") -> dict:
    """Is what the slide states really in the teacher's material? Its fact-like numbers must
    all appear there, and for English concept and diagram slides at least half of the content
    words too. The slide's linked excerpts count first, then all of the lecture's material.
    A slide that fails is marked "review" for the teacher, never changed silently."""
    if slide["kind"] in UNCHECKED_KINDS:
        return {"status": "skip"}
    dismissed = bool((slide.get("check_result") or {}).get("dismissed"))
    linked = " ".join(material[s]["text"] for s in slide.get("source_ids", []) if s in material)
    sources = f"{linked} {all_text}"
    text = _checked_text(slide)
    result = {"status": "ok", "dismissed": dismissed}
    if not text.strip():
        return result
    if not sources.strip():
        return {**result, "status": "review", "reason": "No source passage is linked to this slide."}
    known = set(_NUM_RE.findall(sources.translate(_DIGITS)))
    missing = sorted(_fact_numbers(text, slide["kind"] in LENIENT_KINDS) - known)
    if missing:
        return {**result, "status": "review", "reason": f"Numbers not found in your material: {', '.join(missing[:5])}."}
    if language == "en" and slide["kind"] in ("concept", "diagram"):
        words = _words(text)
        if len(words) >= 5:
            coverage = len(words & _words(sources)) / len(words)
            if coverage < MIN_WORD_COVERAGE:
                return {
                    **result, "status": "review",
                    "reason": "Most of this slide's wording isn't in your material. Check the facts before class.",
                }
    return result


def _clock(minutes: int) -> str:
    return f"{minutes // 60}:{minutes % 60:02d}" if minutes >= 60 else f"{minutes} min"


STUDENT_ACTIVITY = {
    "en": {"hook": "Discuss the opening question", "check": "Answer the quick check", "example": "Work through the example",
           "diagram": "Follow the diagram", "homework": "Note down the homework", "default": "Listen and take notes",
           "quiz": "Answer the quiz questions"},
    "ur": {"hook": "ابتدائی سوال پر گفتگو", "check": "فوری سوال کا جواب", "example": "مثال حل کرنا",
           "diagram": "خاکہ سمجھنا", "homework": "ہوم ورک نوٹ کرنا", "default": "سننا اور نوٹس لینا",
           "quiz": "کوئز کے سوالات حل کرنا"},
    "roman_ur": {"hook": "Shuru ke sawal par guftagu", "check": "Fori sawal ka jawab", "example": "Misaal hal karna",
                 "diagram": "Khaaka samajhna", "homework": "Homework note karna", "default": "Sunna aur notes lena",
                 "quiz": "Quiz ke sawalat hal karna"},
}


def build_lesson_plan(slides: list[dict], duration: int, language: str, quiz_len: int) -> list[dict]:
    """Minute-by-minute plan: consecutive slides of one section form one block; each block's
    minutes come from its slides' notes, scaled so the lecture fits its length."""
    labels = LABELS.get(language, LABELS["en"])
    acts = STUDENT_ACTIVITY.get(language, STUDENT_ACTIVITY["en"])
    blocks: list[dict] = []
    for number, slide in enumerate(slides, start=1):
        name = slide.get("section") or (labels["intro"] if slide["kind"] in ("title", "objectives", "hook") else labels["wrap"])
        if not blocks or blocks[-1]["activity"] != name:
            blocks.append({"activity": name, "slides": [], "raw": 0, "kinds": []})
        blocks[-1]["slides"].append(number)
        blocks[-1]["raw"] += slide["notes"]["minutes"]
        blocks[-1]["kinds"].append(slide["kind"])
    quiz_block = duration >= 45 and quiz_len > 0
    available = duration - (QUIZ_MINUTES if quiz_block else 0)
    raw_total = sum(b["raw"] for b in blocks) or 1
    for b in blocks:
        b["minutes"] = max(1, round(b["raw"] * available / raw_total))
    diff = available - sum(b["minutes"] for b in blocks)
    if blocks and diff:
        biggest = max(blocks, key=lambda b: b["minutes"])
        biggest["minutes"] = max(1, biggest["minutes"] + diff)
    if quiz_block:
        blocks.append({"activity": labels["quiz"], "slides": [], "minutes": QUIZ_MINUTES, "kinds": ["quiz"]})

    plan, clock = [], 0
    for b in blocks:
        doing = [acts[k] for k in ("hook", "example", "diagram", "check", "homework", "quiz") if k in b["kinds"]]
        plan.append({
            "start": _clock(clock) if clock else "0 min", "end": _clock(clock + b["minutes"]), "minutes": b["minutes"],
            "activity": b["activity"], "slides": b["slides"], "students": "; ".join(doing) or acts["default"],
        })
        clock += b["minutes"]
    return plan


def build_handout(content: dict) -> dict:
    sections: dict[str, list[str]] = {}
    for slide in content["slides"]:
        if slide["kind"] in ("concept", "example", "diagram") and slide.get("section"):
            points = sections.setdefault(slide["section"], [])
            extra = [f"{a}: {b}" if b else a for a, b in diagrams.lines(slide["diagram"])] if slide.get("diagram") else []
            for b in [*(slide.get("bullets") or []), *extra]:
                if len(points) < 6 and b not in points:
                    points.append(b)
    return {
        "title": content["title"],
        "objectives": content.get("objectives", []),
        "sections": [{"title": t, "points": p} for t, p in sections.items() if p],
        "terms": content.get("terms", []),
        "takeaways": content.get("takeaways", []),
    }


def recompute(content: dict, material: list[dict], language: str, duration: int) -> dict:
    """Re-derive everything computed from the slides (after building or after an edit)."""
    by_id = {m["id"]: m for m in material}
    all_text = " ".join(m["text"] for m in material)
    for slide in content["slides"]:
        slide["sources"] = [
            {"id": m["id"], "filename": m["filename"], "ref": m["ref"], "doc_id": m["doc_id"], "page": m["page"], "time": m["time"]}
            for m in (by_id.get(s) for s in slide.get("source_ids", []))
            if m
        ]
        slide["check_result"] = check_slide(slide, by_id, language, all_text)
    content["lesson_plan"] = build_lesson_plan(content["slides"], duration, language, len(content.get("quiz", [])))
    content["handout"] = build_handout(content)
    content["review_count"] = sum(
        1 for s in content["slides"] if s["check_result"].get("status") == "review" and not s["check_result"].get("dismissed")
    )
    return content


# ------------------------------------------------------------------ 6. build the whole lecture


def _fixed_slide(kind: str, title: str, *, bullets=None, say: str = "", minutes: int = 1, section: str = "", **extra) -> dict:
    slide = {
        "id": uuid.uuid4().hex[:8], "kind": kind, "title": title, "bullets": bullets or [],
        "notes": {"say": say, "minutes": minutes, "questions": []}, "source_ids": [], "section": section,
    }
    slide.update({k: v for k, v in extra.items() if v})
    return slide


def build_lecture(
    *,
    outline: dict,
    title: str,
    subject: str | None,
    level: str,
    duration: int,
    language: str,
    user_id: uuid.UUID,
    document_ids: list[uuid.UUID],
    progress: Callable[[int, str], None] = lambda p, label: None,
) -> dict:
    labels = LABELS.get(language, LABELS["en"])
    sections = outline["sections"]
    intro = outline.get("intro_notes") or {}
    warnings: list[str] = []
    slides: list[dict] = [
        _fixed_slide("title", title, say=intro.get("welcome", ""),
                     subtitle=" · ".join(p for p in [subject or "", LEVEL_NAMES.get(level, "").split(" (")[0], f"{duration} min"] if p)),
    ]
    if outline.get("objectives"):
        slides.append(_fixed_slide("objectives", labels["objectives"], bullets=outline["objectives"], say=intro.get("objectives", "")))
    if outline.get("hook"):
        slides.append(_fixed_slide("hook", labels["hook"], bullets=[outline["hook"]], say=intro.get("hook", ""), minutes=2))

    mistakes: list[dict] = []
    terms: list[dict] = []
    mistake_sources: list[str] = []
    written = 0
    for i, section in enumerate(sections, start=1):
        progress(5 + int(75 * (i - 1) / len(sections)), f"Writing slides for \"{section['title']}\" ({i} of {len(sections)})")
        part = write_section(section, outline, title=title, level=level, language=language, user_id=user_id,
                             document_ids=document_ids)
        if not part:
            warnings.append(f"Slides for \"{section['title']}\" couldn't be written. Add them yourself or build the lecture again.")
            continue
        written += 1
        slides.extend(part["slides"])
        mistakes.extend(part["mistakes"])
        if part["mistakes"]:
            mistake_sources.extend(s for s in part["source_ids"][:3] if s not in mistake_sources)
        terms.extend(t for t in part["terms"] if t["term"].lower() not in {x["term"].lower() for x in terms})
    if not written:
        raise LectureError("The AI couldn't write the slides right now. Please try again in a minute.")
    if len(slides) > MAX_SLIDES - 3:
        slides = slides[: MAX_SLIDES - 3]

    progress(85, "Writing the summary, quiz and homework")
    wrap = write_wrap_up(slides, mistakes, title=title, level=level, language=language, duration=duration, user_id=user_id)
    if not wrap["quiz"]:
        wrap["quiz"] = [dict(s["check"], slide=s["title"]) for s in slides if s.get("check")]
        warnings.append("The class quiz was made from the quick-check questions because the AI was busy.")
    if not wrap["takeaways"]:
        wrap["takeaways"] = [p for s in sections for p in s.get("points", [])[:1]][:6]

    if mistakes:
        slides.append(_fixed_slide(
            "mistakes", labels["mistakes"], bullets=[f"{m['mistake']} → {m['fix']}" for m in mistakes[:5]],
            say=wrap["notes"].get("mistakes", ""), minutes=2,
        ))
        slides[-1]["source_ids"] = mistake_sources[:12]
    slides.append(_fixed_slide("summary", labels["summary"], bullets=wrap["takeaways"], say=wrap["notes"].get("summary", ""), minutes=2))
    if wrap["homework"]:
        slides.append(_fixed_slide(
            "homework", labels["homework"], bullets=[f"{h['task']} ({h['marks']} {labels['marks']})" for h in wrap["homework"]],
            say=wrap["notes"].get("homework", ""),
        ))

    progress(95, "Checking the slides against your material")
    content = {
        "title": title, "objectives": outline.get("objectives", []), "slides": slides, "quiz": wrap["quiz"],
        "homework": wrap["homework"], "takeaways": wrap["takeaways"], "terms": terms[:20],
        "mistakes": mistakes, "warnings": warnings,
    }
    return recompute(content, outline["material"], language, duration)


# ------------------------------------------------------------------ 7. one-slide fixes

IMPROVE_PROMPT = """You are an experienced teacher of {level} students improving one slide of a lecture called "{title}".
CURRENT SLIDE (JSON):
{slide}

MATERIAL the slide is based on:
{excerpts}

Task: {instruction}
Return ONLY the improved slide as one JSON object with the fields: "kind", "title", "bullets", optional "example", "diagram" or "check" (same formats as in the current slide), "notes" ({{"say", "minutes", "questions"}}) and "source_ids".
Rules:
- Facts, numbers, formulas and definitions must come from the MATERIAL. Examples and analogies may be made up but must not contradict it.
- Keep "kind" the same unless the task says otherwise.
- {language_rule}"""

IMPROVE_ACTIONS = {
    "simpler": "Make it easier for weaker students: simpler words, shorter bullets, and one everyday analogy in notes.say. Keep the same facts.",
    "example": "Add a concrete worked or real-life example in the field \"example\" (2 to 4 sentences) and mention it in notes.say. Keep the existing bullets.",
    "shorter": "Make it shorter: at most 3 bullets of at most 10 words each, and notes.say of at most 70 words. Keep the most important facts.",
    "regenerate": "Rewrite this slide from scratch so it teaches the same idea more clearly.",
    "diagram": "Turn this slide into a diagram slide (\"kind\": \"diagram\") that shows the same idea as a picture. Choose the diagram type whose shape matches the idea, keep the same facts, and rewrite notes.say to walk through the diagram in order.\n\n{diagrams}",
}


def improve_slide(slide: dict, action: str, outline: dict, *, title: str, level: str, language: str,
                  user_id: uuid.UUID) -> dict:
    if action not in IMPROVE_ACTIONS:
        raise LectureError("Unknown change.")
    if slide["kind"] in ("title",):
        raise LectureError("The title slide can be edited directly.")
    if action == "diagram" and slide["kind"] in ("check", "hook", "homework"):
        raise LectureError("This kind of slide can't be turned into a diagram.")
    kind = "diagram" if action == "diagram" else slide["kind"]
    by_id = {m["id"]: m for m in outline.get("material") or []}
    chunks = [by_id[s] for s in slide.get("source_ids", []) if s in by_id][:4]
    view = {k: slide[k] for k in ("kind", "title", "bullets", "example", "diagram", "check", "notes", "source_ids") if k in slide}
    prompt = IMPROVE_PROMPT.format(
        level=level_label(level), title=title, slide=json.dumps(view, ensure_ascii=False),
        excerpts=_excerpts(chunks, CHUNK_CHARS) if chunks else "(no linked material: keep the slide's existing facts only)",
        instruction=IMPROVE_ACTIONS[action].replace("{diagrams}", diagrams.GUIDE), language_rule=_language_rule(language),
    )
    data = _call_json(prompt, user_id, language, temperature=0.4)
    if not data:
        raise LectureError("The AI couldn't change this slide right now. Please try again.")
    data["kind"] = kind
    new = clean_slide(data, by_id, default_kind=kind, keep_id=slide["id"])
    if action == "diagram" and new and new["kind"] != "diagram":
        raise LectureError("The AI couldn't find a diagram that fits this slide. Try another slide.")
    if not new:
        raise LectureError("The AI's version of this slide wasn't usable. Please try again.")
    new["section"] = slide.get("section", "")
    if not new["source_ids"]:
        new["source_ids"] = slide.get("source_ids", [])
    if action != "example" and "example" in slide and "example" not in new:
        new["example"] = slide["example"]
    return new


def refresh_wrap_up(content: dict, outline: dict, *, level: str, language: str, duration: int, user_id: uuid.UUID) -> dict:
    """Write the quiz, homework and takeaways again from the slides as they are now."""
    wrap = write_wrap_up(content["slides"], content.get("mistakes", []), title=content["title"], level=level,
                         language=language, duration=duration, user_id=user_id)
    if not wrap["quiz"] and not wrap["homework"]:
        raise LectureError("The AI couldn't write a new quiz right now. Please try again.")
    labels = LABELS.get(language, LABELS["en"])
    content["quiz"], content["homework"] = wrap["quiz"] or content.get("quiz", []), wrap["homework"] or content.get("homework", [])
    if wrap["takeaways"]:
        content["takeaways"] = wrap["takeaways"]
    for slide in content["slides"]:
        if slide["kind"] == "summary" and wrap["takeaways"]:
            slide["bullets"] = wrap["takeaways"]
        if slide["kind"] == "homework" and wrap["homework"]:
            slide["bullets"] = [f"{h['task']} ({h['marks']} {labels['marks']})" for h in wrap["homework"]]
    return recompute(content, outline["material"], language, duration)
