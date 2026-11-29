"""Word documents for a lecture:

- the teacher pack: lesson plan, slide-by-slide teaching notes, the class quiz with its
  answer key, homework with a marking guide, and the slides to check before class;
- the student handout: objectives, key points, key terms, summary, the quiz without answers
  and the homework.

Word documents rather than PDFs so the teacher can edit them. Urdu is set right-to-left."""

import io

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from app.rag import lecture_diagrams as diagrams

URDU_LETTERS = ["الف", "ب", "ج", "د", "ہ"]
INK = RGBColor(0x17, 0x2B, 0x3F)
MUTED = RGBColor(0x5F, 0x6B, 0x76)
ACCENT = RGBColor(0xB4, 0x55, 0x1E)

WORDS = {
    "en": {
        "pack": "Teacher pack", "handout": "Student handout", "plan": "Lesson plan", "time": "Time",
        "activity": "Activity", "slides": "Slides", "students": "Students", "notes": "Slide-by-slide notes",
        "slide": "Slide", "say": "Say", "minutes": "min", "ask": "Students may ask", "answer": "Answer",
        "source": "Source", "quiz": "Class quiz", "key": "answer key", "homework": "Homework", "guide": "Marking guide",
        "marks": "marks", "review": "Check these slides before class", "none_review": "Every slide passed the source check.",
        "objectives": "In this lesson you will learn to", "points": "Key points", "terms": "Key terms", "term": "Term",
        "meaning": "Meaning", "summary": "Summary", "name": "Name: ____________________    Class: __________",
        "example": "Example",
    },
    "ur": {
        "pack": "استاد کے لیے", "handout": "طلبہ کے لیے", "plan": "سبق کا منصوبہ", "time": "وقت",
        "activity": "سرگرمی", "slides": "سلائیڈز", "students": "طلبہ", "notes": "ہر سلائیڈ کے نوٹس",
        "slide": "سلائیڈ", "say": "کہیں", "minutes": "منٹ", "ask": "طلبہ پوچھ سکتے ہیں", "answer": "جواب",
        "source": "ماخذ", "quiz": "کلاس کوئز", "key": "جوابات", "homework": "ہوم ورک", "guide": "نمبر دینے کی رہنمائی",
        "marks": "نمبر", "review": "کلاس سے پہلے یہ سلائیڈز جانچیں", "none_review": "تمام سلائیڈز ماخذ سے مطابقت رکھتی ہیں۔",
        "objectives": "اس سبق میں آپ سیکھیں گے", "points": "اہم نکات", "terms": "اہم اصطلاحات", "term": "اصطلاح",
        "meaning": "مطلب", "summary": "خلاصہ", "name": "نام: ____________________    جماعت: __________",
        "example": "مثال",
    },
    "roman_ur": {
        "pack": "Ustad ke liye", "handout": "Talaba ke liye", "plan": "Sabaq ka mansooba", "time": "Waqt",
        "activity": "Sargarmi", "slides": "Slides", "students": "Talaba", "notes": "Har slide ke notes",
        "slide": "Slide", "say": "Kahein", "minutes": "minute", "ask": "Talaba pooch sakte hain", "answer": "Jawab",
        "source": "Makhaz", "quiz": "Class quiz", "key": "jawabaat", "homework": "Homework", "guide": "Number dene ki rehnumai",
        "marks": "number", "review": "Class se pehle ye slides jaanchein", "none_review": "Tamam slides makhaz se mutabiqat rakhti hain.",
        "objectives": "Is sabaq mein aap seekhenge", "points": "Aham nukaat", "terms": "Aham istilahaat", "term": "Istilah",
        "meaning": "Matlab", "summary": "Khulasa", "name": "Naam: ____________________    Jamaat: __________",
        "example": "Misaal",
    },
}


class _Doc:
    def __init__(self, meta: dict):
        self.rtl = meta.get("language") == "ur"
        self.w = WORDS.get(meta.get("language"), WORDS["en"])
        self.doc = Document()
        style = self.doc.styles["Normal"]
        style.font.name = "Arial" if self.rtl else "Calibri"
        style.font.size = Pt(11)
        for name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
            s = self.doc.styles[name]
            s.font.name = "Arial" if self.rtl else "Cambria"
            s.font.color.rgb = INK

    def letter(self, i: int) -> str:
        return f"{URDU_LETTERS[i]}۔" if self.rtl else f"{'ABCDE'[i]}."

    def _fix(self, paragraph):
        if self.rtl:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            pPr = paragraph._p.get_or_add_pPr()
            pPr.append(pPr.makeelement(qn("w:bidi"), {}))
            for run in paragraph.runs:
                rPr = run._r.get_or_add_rPr()
                rPr.append(rPr.makeelement(qn("w:rtl"), {}))
        return paragraph

    def heading(self, text: str, level: int):
        return self._fix(self.doc.add_heading(text, level))

    def para(self, text: str = "", *, bold_lead: str | None = None, color=None, size=None, style=None):
        p = self.doc.add_paragraph(style=style)
        if bold_lead:
            r = p.add_run(f"{bold_lead}: ")
            r.bold = True
        r = p.add_run(text)
        if color is not None:
            r.font.color.rgb = color
        if size:
            r.font.size = Pt(size)
        return self._fix(p)

    def bullet(self, text: str, bold_lead: str | None = None):
        return self.para(text, bold_lead=bold_lead, style="List Bullet")

    def numbered(self, text: str):
        return self.para(text, style="List Number")

    def table(self, header: list[str], rows: list[list[str]]):
        t = self.doc.add_table(rows=1, cols=len(header))
        t.style = "Light Grid Accent 1"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, h in enumerate(header):
            cell = t.rows[0].cells[i]
            cell.text = h
            cell.paragraphs[0].runs[0].bold = True
            self._fix(cell.paragraphs[0])
        for row in rows:
            cells = t.add_row().cells
            for i, value in enumerate(row):
                cells[i].text = value
                self._fix(cells[i].paragraphs[0])
        if self.rtl:
            tblPr = t._tbl.tblPr
            tblPr.append(tblPr.makeelement(qn("w:bidiVisual"), {}))
        self.doc.add_paragraph()
        return t

    def header(self, title: str, kind: str, meta: dict):
        self._fix(self.doc.add_heading(title, 0))
        line = " · ".join(p for p in [kind, meta.get("subject") or "", meta.get("level_label") or "", f"{meta.get('duration')} {self.w['minutes']}"] if p)
        self.para(line, color=MUTED)

    def bytes(self) -> bytes:
        out = io.BytesIO()
        self.doc.save(out)
        return out.getvalue()


def _source_text(slide: dict) -> str:
    return "; ".join(dict.fromkeys(f"{s['filename']} {s['ref']}".strip() for s in slide.get("sources") or []))


def build_teacher_pack_docx(content: dict, meta: dict) -> bytes:
    d = _Doc(meta)
    w = d.w
    d.header(content["title"], w["pack"], meta)

    d.heading(w["plan"], 1)
    d.table(
        [w["time"], w["activity"], w["slides"], w["students"]],
        [[f"{r['start']} – {r['end']}", r["activity"], ", ".join(str(n) for n in r["slides"]) or "–", r["students"]]
         for r in content.get("lesson_plan", [])],
    )

    review = [
        (i, s) for i, s in enumerate(content["slides"], start=1)
        if (s.get("check_result") or {}).get("status") == "review" and not s["check_result"].get("dismissed")
    ]
    d.heading(w["review"], 2)
    if review:
        for i, s in review:
            d.bullet(s["check_result"].get("reason", ""), bold_lead=f"{w['slide']} {i} ({s['title']})")
    else:
        d.para(w["none_review"])

    d.heading(w["notes"], 1)
    for i, s in enumerate(content["slides"], start=1):
        d.heading(f"{w['slide']} {i}: {s['title'] or w['quiz']}", 2)
        for b in s.get("bullets") or []:
            d.bullet(b)
        if s.get("example"):
            d.para(s["example"], bold_lead=w["example"])
        if s.get("diagram"):
            for label, text in diagrams.lines(s["diagram"]):
                if text:
                    d.bullet(text, bold_lead=label)
                else:
                    d.bullet(label)
        check = s.get("check")
        if check:
            d.para(check["question"])
            for j, option in enumerate(check["options"]):
                d.bullet(f"{d.letter(j)} {option}")
            d.para(f"{d.letter(check['answer_index'])} {check.get('explanation', '')}", bold_lead=w["answer"], color=ACCENT)
        notes = s.get("notes") or {}
        if notes.get("say"):
            d.para(notes["say"], bold_lead=w["say"])
        d.para(f"{notes.get('minutes', 1)} {w['minutes']}", bold_lead=w["time"], color=MUTED)
        for q in notes.get("questions") or []:
            d.para(f"{q['q']} → {q['a']}", bold_lead=w["ask"])
        if _source_text(s):
            d.para(_source_text(s), bold_lead=w["source"], color=MUTED, size=9)

    if content.get("quiz"):
        d.heading(f"{w['quiz']} – {w['key']}", 1)
        for i, q in enumerate(content["quiz"], start=1):
            d.para(f"{i}. {q['question']}")
            for j, option in enumerate(q["options"]):
                p = d.para(f"   {d.letter(j)} {option}")
                if j == q["answer_index"]:
                    for r in p.runs:
                        r.bold = True
                        r.font.color.rgb = ACCENT
            if q.get("explanation"):
                d.para(q["explanation"], color=MUTED, size=10)

    if content.get("homework"):
        d.heading(f"{w['homework']} – {w['guide']}", 1)
        for i, h in enumerate(content["homework"], start=1):
            d.para(f"{i}. {h['task']} ({h['marks']} {w['marks']})")
            if h.get("guide"):
                d.para(h["guide"], bold_lead=w["guide"], color=MUTED)
    return d.bytes()


def build_handout_docx(content: dict, meta: dict) -> bytes:
    d = _Doc(meta)
    w = d.w
    handout = content.get("handout") or {}
    d.header(content["title"], w["handout"], meta)
    d.para(w["name"])

    if handout.get("objectives"):
        d.heading(w["objectives"], 1)
        for o in handout["objectives"]:
            d.bullet(o)
    if handout.get("sections"):
        d.heading(w["points"], 1)
        for section in handout["sections"]:
            d.heading(section["title"], 2)
            for p in section["points"]:
                d.bullet(p)
    if handout.get("terms"):
        d.heading(w["terms"], 1)
        d.table([w["term"], w["meaning"]], [[t["term"], t["meaning"]] for t in handout["terms"]])
    if handout.get("takeaways"):
        d.heading(w["summary"], 1)
        for t in handout["takeaways"]:
            d.bullet(t)
    if content.get("quiz"):
        d.heading(w["quiz"], 1)
        for i, q in enumerate(content["quiz"], start=1):
            d.para(f"{i}. {q['question']}")
            for j, option in enumerate(q["options"]):
                d.para(f"   ☐ {d.letter(j)} {option}")
    if content.get("homework"):
        d.heading(w["homework"], 1)
        for i, h in enumerate(content["homework"], start=1):
            d.para(f"{i}. {h['task']} ({h['marks']} {w['marks']})")
    return d.bytes()
