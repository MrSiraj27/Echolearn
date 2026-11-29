"""The diagram types a lecture slide can have, shared by the slide writer, the source check,
the PowerPoint and Word exports.

Each diagram is plain JSON the model writes and the teacher can edit. Everything is drawn as
editable shapes (or a native chart / table), never as a picture, so a teacher can change any
label in PowerPoint. Realistic drawings (the inside of a leaf, a heart) are deliberately not
attempted: a model gets those wrong, and a wrong diagram is worse than none.
"""

import re

TYPES = ("flow", "cycle", "timeline", "compare", "tree", "mindmap", "cause_effect", "ipo", "venn", "table", "chart")

# Shown to the model, which picks the type that matches the idea's real structure.
GUIDE = """Diagram types (pick the one whose shape matches the idea; all text short):
  {"type": "flow", "items": [{"label": "2-5 words", "detail": "max 12 words"}]}  - steps of a process in order (3-6 items)
  {"type": "cycle", "items": [...same...]}  - stages that repeat in a loop (3-6 items)
  {"type": "timeline", "items": [...same...]}  - events or stages in time order (3-6 items)
  {"type": "compare", "left": {"label": "...", "points": ["..."]}, "right": {"label": "...", "points": ["..."]}}  - two things side by side
  {"type": "venn", "left": {"label": "...", "points": ["..."]}, "right": {"label": "...", "points": ["..."]}, "both": ["what they share"]}  - two things that overlap
  {"type": "tree", "root": "...", "children": [{"label": "...", "children": [{"label": "..."}]}]}  - a classification or hierarchy (2-5 branches, up to 4 leaves each)
  {"type": "mindmap", "center": "...", "branches": [{"label": "...", "detail": "max 10 words"}]}  - parts or features of one thing (3-6 branches)
  {"type": "cause_effect", "causes": [{"label": "...", "detail": "..."}], "effect": {"label": "...", "detail": "..."}}  - several causes leading to one result
  {"type": "ipo", "inputs": ["..."], "process": "...", "outputs": ["..."]}  - what goes in, what happens, what comes out
  {"type": "table", "columns": ["2-4 headings"], "rows": [["one cell per column"]]}  - comparing 3 or more things on the same features (2-6 rows)
  {"type": "chart", "chart": "bar" | "line", "title": "...", "labels": ["..."], "values": [numbers], "unit": "..."}  - ONLY when the material gives the actual numbers (3-8 values)"""

MAX_LABEL, MAX_DETAIL = 40, 120


def _clean(value) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _short(text_fn, value, limit):
    return text_fn(value, limit)


def _items(raw, text, low=2, high=6):
    items = [
        {"label": text(i.get("label"), MAX_LABEL), "detail": text(i.get("detail"), MAX_DETAIL)}
        for i in (raw or [])
        if isinstance(i, dict) and _clean(i.get("label"))
    ][:high]
    return items if len(items) >= low else None


def _strings(raw, text, limit, high):
    return [text(v, limit) for v in (raw or []) if isinstance(v, (str, int, float)) and _clean(v)][:high]


def _side(raw, text):
    s = raw if isinstance(raw, dict) else {}
    points = _strings(s.get("points"), text, MAX_DETAIL, 5)
    if not _clean(s.get("label")) or not points:
        return None
    return {"label": text(s.get("label"), MAX_LABEL), "points": points}


def _number(value):
    try:
        n = float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    return int(n) if n.is_integer() else round(n, 4)


def clean(raw, text) -> dict | None:
    """A diagram reduced to its known fields, or None if it isn't usable. `text` is the
    caller's text cleaner (one line, no Markdown, cut to a length)."""
    if not isinstance(raw, dict) or raw.get("type") not in TYPES:
        return None
    kind = raw["type"]
    if kind in ("flow", "cycle", "timeline"):
        items = _items(raw.get("items"), text, 3 if kind == "cycle" else 2)
        return {"type": kind, "items": items} if items else None
    if kind in ("compare", "venn"):
        left, right = _side(raw.get("left"), text), _side(raw.get("right"), text)
        if not left or not right:
            return None
        out = {"type": kind, "left": left, "right": right}
        if kind == "venn":
            out["both"] = _strings(raw.get("both"), text, MAX_DETAIL, 4)
            if not out["both"]:
                return None
        return out
    if kind == "tree":
        children = []
        for c in (raw.get("children") or [])[:5]:
            if isinstance(c, dict) and _clean(c.get("label")):
                leaves = [text(g.get("label") if isinstance(g, dict) else g, MAX_LABEL)
                          for g in (c.get("children") or []) if _clean(g.get("label") if isinstance(g, dict) else g)][:4]
                children.append({"label": text(c.get("label"), MAX_LABEL), "children": [{"label": leaf} for leaf in leaves]})
        if not _clean(raw.get("root")) or len(children) < 2:
            return None
        return {"type": "tree", "root": text(raw.get("root"), MAX_LABEL), "children": children}
    if kind == "mindmap":
        branches = _items(raw.get("branches"), text, 3)
        if not _clean(raw.get("center")) or not branches:
            return None
        return {"type": "mindmap", "center": text(raw.get("center"), MAX_LABEL), "branches": branches}
    if kind == "cause_effect":
        causes = _items(raw.get("causes"), text, 2, 5)
        effect = raw.get("effect") if isinstance(raw.get("effect"), dict) else {"label": raw.get("effect")}
        if not causes or not _clean(effect.get("label")):
            return None
        return {"type": "cause_effect", "causes": causes,
                "effect": {"label": text(effect.get("label"), MAX_LABEL), "detail": text(effect.get("detail"), MAX_DETAIL)}}
    if kind == "ipo":
        inputs, outputs = _strings(raw.get("inputs"), text, MAX_LABEL, 5), _strings(raw.get("outputs"), text, MAX_LABEL, 5)
        if not inputs or not outputs or not _clean(raw.get("process")):
            return None
        return {"type": "ipo", "inputs": inputs, "process": text(raw.get("process"), 60), "outputs": outputs}
    if kind == "table":
        columns = _strings(raw.get("columns"), text, MAX_LABEL, 4)
        if len(columns) < 2:
            return None
        rows = []
        for r in (raw.get("rows") or [])[:6]:
            if isinstance(r, list) and any(_clean(c) for c in r):
                cells = [text(c, 80) for c in r[: len(columns)]]
                rows.append(cells + [""] * (len(columns) - len(cells)))
        return {"type": "table", "columns": columns, "rows": rows} if len(rows) >= 2 else None
    # chart
    labels = _strings(raw.get("labels"), text, 30, 8)
    values = [_number(v) for v in (raw.get("values") or [])][: len(labels)]
    if len(labels) < 2 or len(values) != len(labels) or any(v is None for v in values):
        return None
    return {"type": "chart", "chart": "line" if raw.get("chart") == "line" else "bar",
            "title": text(raw.get("title"), 80), "labels": labels, "values": values, "unit": text(raw.get("unit"), 20)}


def lines(d: dict) -> list[tuple[str, str]]:
    """The diagram as readable (label, text) lines, for Word files, the handout and prompts."""
    t = d["type"]
    if t in ("flow", "cycle", "timeline"):
        return [(i["label"], i["detail"]) for i in d["items"]]
    if t in ("compare", "venn"):
        out = [(d["left"]["label"], "; ".join(d["left"]["points"])), (d["right"]["label"], "; ".join(d["right"]["points"]))]
        if t == "venn":
            out.append(("Both", "; ".join(d["both"])))
        return out
    if t == "tree":
        return [(c["label"], ", ".join(g["label"] for g in c["children"])) for c in d["children"]]
    if t == "mindmap":
        return [(b["label"], b["detail"]) for b in d["branches"]]
    if t == "cause_effect":
        return [*[(c["label"], c["detail"]) for c in d["causes"]], ("→ " + d["effect"]["label"], d["effect"]["detail"])]
    if t == "ipo":
        return [("In", ", ".join(d["inputs"])), (d["process"], ""), ("Out", ", ".join(d["outputs"]))]
    if t == "table":
        return [(r[0], "; ".join(f"{c}: {v}" for c, v in zip(d["columns"][1:], r[1:]) if v)) for r in d["rows"]]
    unit = f" {d['unit']}" if d.get("unit") else ""
    return [(label, f"{value}{unit}") for label, value in zip(d["labels"], d["values"])]


def text_of(d: dict) -> str:
    """All of the diagram's words and numbers, for the source check."""
    t = d["type"]
    parts = []
    if t == "tree":
        parts.append(d["root"])
    elif t == "mindmap":
        parts.append(d["center"])
    elif t == "ipo":
        parts.append(d["process"])
    elif t == "table":
        parts += d["columns"]
    elif t == "chart":
        parts.append(d.get("title", ""))
    parts += [f"{a} {b}" for a, b in lines(d)]
    return " ".join(parts)
