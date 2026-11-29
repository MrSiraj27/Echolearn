"""The lecture as an editable PowerPoint deck (16:9), with the teacher notes in the notes pane.

Everything is real PowerPoint text, shapes, tables and charts, so the teacher can change any of
it. Only fonts that ship with Office are used. Urdu slides are mirrored right-to-left.

With animations on (the default), slides build up click by click like a teacher would draw on
the board: bullets one at a time, a diagram step by step, the quick-check answer only when the
teacher clicks. Slides fade into each other."""

import io
import math

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

from app.lectures.pptx_animation import Target, apply as apply_animation

INK = RGBColor(0x17, 0x2B, 0x3F)
BLUE = RGBColor(0x1F, 0x5F, 0x8B)
SOFT = RGBColor(0xEA, 0xF1, 0xF7)
LINE = RGBColor(0xC9, 0xD6, 0xE2)
MUTED = RGBColor(0x5F, 0x6B, 0x76)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ACCENT = RGBColor(0xD9, 0x6C, 0x2C)
ACCENT_SOFT = RGBColor(0xFB, 0xEB, 0xDF)
GREEN_SOFT = RGBColor(0xE4, 0xF2, 0xE7)
GREEN = RGBColor(0x2F, 0x7D, 0x4A)
TEAL = RGBColor(0x2A, 0x8C, 0x82)
TEAL_SOFT = RGBColor(0xE2, 0xF3, 0xF1)

W, H = Inches(13.333), Inches(7.5)
URDU_LETTERS = ["الف", "ب", "ج", "د", "ہ"]
MARGIN = Inches(0.6)

TAGS = {
    "en": {"example": "Example", "check": "Quick check", "hook": "Think", "mistakes": "Watch out", "diagram": "Diagram",
           "time": "Time", "ask": "Students may ask", "answer": "Answer", "source": "Source", "review": "Check before class",
           "min": "min", "both": "Both", "in": "In", "out": "Out", "clicks": "Clicks on this slide"},
    "ur": {"example": "مثال", "check": "فوری سوال", "hook": "سوچیں", "mistakes": "خیال رکھیں", "diagram": "خاکہ",
           "time": "وقت", "ask": "طلبہ پوچھ سکتے ہیں", "answer": "جواب", "source": "ماخذ", "review": "کلاس سے پہلے جانچیں",
           "min": "منٹ", "both": "دونوں", "in": "داخل", "out": "حاصل", "clicks": "اس سلائیڈ پر کلک"},
    "roman_ur": {"example": "Misaal", "check": "Fori sawal", "hook": "Sochein", "mistakes": "Khayal rakhein", "diagram": "Khaaka",
                 "time": "Waqt", "ask": "Talaba pooch sakte hain", "answer": "Jawab", "source": "Makhaz",
                 "review": "Class se pehle jaanchein", "min": "minute", "both": "Dono", "in": "Andar", "out": "Haasil",
                 "clicks": "Is slide par clicks"},
}


class _Deck:
    def __init__(self, meta: dict):
        self.meta = meta
        self.rtl = meta.get("language") == "ur"
        self.animate = meta.get("animate", True)
        self.tags = TAGS.get(meta.get("language"), TAGS["en"])
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = W, H
        self.blank = self.prs.slide_layouts[6]
        self.number = 0
        self.steps: list[list[Target]] = []

    def letter(self, i: int) -> str:
        return f"{URDU_LETTERS[i]}۔" if self.rtl else f"{'ABCDE'[i]}."

    def mirror(self, x, w):
        """x for a shape of width w, mirrored left-right on Urdu slides."""
        return int(W - x - w) if self.rtl else int(x)

    # ------------------------------------------------------------ animation steps

    def click(self, *targets: Target) -> None:
        """A new click: these appear together."""
        self.steps.append(list(targets))

    def also(self, *targets: Target) -> None:
        """Appear with the previous click."""
        if self.steps:
            self.steps[-1].extend(targets)
        else:
            self.click(*targets)

    @staticmethod
    def shape(s) -> Target:
        return Target(s)

    @staticmethod
    def line(c) -> Target:
        return Target(c, kind="line")

    # ------------------------------------------------------------ text helpers

    def _para(self, paragraph, text: str, size: int, *, bold=False, color=INK, align=None, font="Calibri"):
        paragraph.text = ""
        run = paragraph.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = "Arial" if self.rtl else font
        if self.rtl:
            paragraph.alignment = PP_ALIGN.RIGHT if align is None or align == PP_ALIGN.LEFT else align
            paragraph._p.get_or_add_pPr().set("rtl", "1")
        elif align is not None:
            paragraph.alignment = align

    def text(self, slide, x, y, w, h, text, size, *, bold=False, color=INK, align=None, anchor=MSO_ANCHOR.TOP,
             font="Calibri", name="Text"):
        box = slide.shapes.add_textbox(int(x), int(y), int(w), int(h))
        box.name = name
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = tf.margin_right = Inches(0.05)
        tf.auto_size = MSO_AUTO_SIZE.NONE
        self._para(tf.paragraphs[0], text, size, bold=bold, color=color, align=align, font=font)
        return box

    def bullets(self, slide, x, y, w, h, items: list[str], size: int, color=INK, name="Bullets"):
        box = slide.shapes.add_textbox(int(x), int(y), int(w), int(h))
        box.name = name
        tf = box.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.NONE
        for i, item in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            self._para(p, item, size, color=color)
            p.space_after = Pt(size * 0.6)
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Emu(Inches(0.38))))
            pPr.set("indent", str(-Emu(Inches(0.3))))
            bu_clr = pPr.makeelement(qn("a:buClr"), {})
            bu_clr.append(bu_clr.makeelement(qn("a:srgbClr"), {"val": "D96C2C"}))
            pPr.append(bu_clr)
            pPr.append(pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"}))
            pPr.append(pPr.makeelement(qn("a:buChar"), {"char": "•"}))
        return box

    def reveal_bullets(self, box, count: int) -> None:
        for i in range(count):
            self.click(Target(box, paragraph=i))

    def box(self, slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="Box", alpha=None):
        s = slide.shapes.add_shape(shape, int(x), int(y), int(w), int(h))
        s.name = name
        s.fill.solid()
        s.fill.fore_color.rgb = fill
        if alpha is not None:  # see-through fill (Venn circles)
            clr = s.fill._xPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
            clr.append(clr.makeelement(qn("a:alpha"), {"val": str(int(alpha * 100000))}))
        if line is None:
            s.line.fill.background()
        else:
            s.line.color.rgb = line
            s.line.width = Pt(1.25)
        s.shadow.inherit = False
        if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
            s.adjustments[0] = 0.12
        return s

    def label_in(self, shape, title: str, detail: str = "", size: int = 16, color=INK, align=PP_ALIGN.CENTER,
                 detail_color=None):
        # Fixed sizes (PowerPoint's shrink-to-fit renders far too small): step down for long text.
        length = len(title) + len(detail)
        size = size if length < 60 else size - 2 if length < 110 else size - 4
        tf = shape.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.1)
        tf.auto_size = MSO_AUTO_SIZE.NONE
        self._para(tf.paragraphs[0], title, size, bold=True, color=color, align=align)
        if detail:
            p = tf.add_paragraph()
            self._para(p, detail, max(size - 4, 11), color=detail_color or (MUTED if color == INK else color), align=align)

    def list_in(self, shape, items: list[str], size: int = 17, color=INK):
        tf = shape.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = tf.margin_right = tf.margin_top = Inches(0.2)
        tf.auto_size = MSO_AUTO_SIZE.NONE
        for j, item in enumerate(items):
            p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
            self._para(p, f"•  {item}", size, color=color, align=PP_ALIGN.LEFT)
            p.space_after = Pt(6)

    def connector(self, slide, x1, y1, x2, y2, arrow=True, color=MUTED, width=2):
        c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, int(x1), int(y1), int(x2), int(y2))
        c.line.color.rgb = color
        c.line.width = Pt(width)
        if arrow:
            ln = c.line._get_or_add_ln()
            ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
        return c

    # ------------------------------------------------------------ slide frames

    def new_slide(self, dark=False):
        slide = self.prs.slides.add_slide(self.blank)
        self.number += 1
        self.steps = []
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = INK if dark else WHITE
        return slide

    def frame(self, slide, title: str, tag: str | None = None):
        tag_w = Inches(2.1) if tag else 0
        self.text(slide, self.mirror(MARGIN, W - 2 * MARGIN - tag_w), Inches(0.42), W - 2 * MARGIN - tag_w, Inches(0.95), title, 32,
                  bold=True, color=INK, font="Cambria", anchor=MSO_ANCHOR.MIDDLE, name="Title")
        if tag:
            pill = self.box(slide, self.mirror(W - MARGIN - Inches(1.9), Inches(1.9)), Inches(0.62), Inches(1.9), Inches(0.5),
                            ACCENT_SOFT, name="Tag")
            self.label_in(pill, tag, size=14, color=ACCENT)
        self.connector(slide, MARGIN, Inches(1.45), W - MARGIN, Inches(1.45), arrow=False, color=LINE, width=1)
        self.text(slide, MARGIN, H - Inches(0.5), Inches(9), Inches(0.35), self.meta.get("title", ""), 11, color=MUTED, name="Footer")
        self.text(slide, W - MARGIN - Inches(1), H - Inches(0.5), Inches(1), Inches(0.35), str(self.number), 11,
                  color=MUTED, align=PP_ALIGN.RIGHT, name="Slide number")

    def finish(self, slide, data: dict):
        if self.animate:
            apply_animation(slide, self.steps)
        n = data.get("notes") or {}
        t = self.tags
        parts = []
        if n.get("say"):
            parts.append(n["say"])
        clicks = len([s for s in self.steps if s]) if self.animate else 0
        parts.append(f"{t['time']}: {n.get('minutes', 1)} {t['min']}" + (f" · {t['clicks']}: {clicks}" if clicks else ""))
        if data.get("example"):
            parts.append(f"{t['example']}: {data['example']}")
        check = data.get("check")
        if check:
            letter = self.letter(check["answer_index"])
            parts.append(f"{t['answer']}: {letter} {check['options'][check['answer_index']]}. {check.get('explanation', '')}".strip())
        for q in n.get("questions") or []:
            parts.append(f"{t['ask']}: {q['q']}\n→ {q['a']}")
        sources = data.get("sources") or []
        if sources:
            parts.append(f"{t['source']}: " + "; ".join(dict.fromkeys(f"{s['filename']} {s['ref']}".strip() for s in sources)))
        result = data.get("check_result") or {}
        if result.get("status") == "review" and not result.get("dismissed"):
            parts.append(f"⚠ {t['review']}: {result.get('reason', '')}")
        slide.notes_slide.notes_text_frame.text = "\n\n".join(parts)

    # ------------------------------------------------------------ slide kinds

    def title_slide(self, data: dict):
        slide = self.new_slide(dark=True)
        self.text(slide, MARGIN + Inches(0.3), Inches(2.3), W - 2 * MARGIN - Inches(0.6), Inches(1.8), data["title"], 46,
                  bold=True, color=WHITE, font="Cambria", anchor=MSO_ANCHOR.BOTTOM, name="Title")
        self.box(slide, self.mirror(MARGIN + Inches(0.35), Inches(1.3)), Inches(4.3), Inches(1.3), Inches(0.08), ACCENT,
                 shape=MSO_SHAPE.RECTANGLE, name="Accent")
        if data.get("subtitle"):
            self.text(slide, MARGIN + Inches(0.3), Inches(4.55), W - 2 * MARGIN, Inches(0.7), data["subtitle"], 20,
                      color=RGBColor(0xBF, 0xD3, 0xE6), name="Subtitle")
        self.finish(slide, data)

    def bullet_slide(self, data: dict, tag: str | None = None):
        slide = self.new_slide()
        self.frame(slide, data["title"], tag)
        items = data.get("bullets") or []
        total = sum(len(b) for b in items)
        size = 24 if total < 260 else 21 if total < 420 else 18
        top, height = Inches(1.75), H - Inches(2.5)
        if data.get("example"):
            width = Inches(6.9)
            panel_w = W - 2 * MARGIN - width - Inches(0.35)
            box = self.bullets(slide, self.mirror(MARGIN, width), top, width, height, items, min(size, 21))
            panel = self.box(slide, self.mirror(MARGIN + width + Inches(0.35), panel_w), top, panel_w, height, SOFT, name="Example")
            tf = panel.text_frame
            tf.word_wrap = True
            tf.vertical_anchor = MSO_ANCHOR.TOP
            tf.margin_left = tf.margin_right = tf.margin_top = Inches(0.25)
            tf.auto_size = MSO_AUTO_SIZE.NONE
            self._para(tf.paragraphs[0], self.tags["example"], 16, bold=True, color=BLUE, align=PP_ALIGN.LEFT)
            p = tf.add_paragraph()
            self._para(p, data["example"], 18 if len(data["example"]) < 300 else 15, color=INK, align=PP_ALIGN.LEFT)
            self.reveal_bullets(box, len(items))
            self.click(self.shape(panel))
        else:
            box = self.bullets(slide, MARGIN, top, W - 2 * MARGIN, height, items, size)
            self.reveal_bullets(box, len(items))
        self.finish(slide, data)

    def hook_slide(self, data: dict):
        slide = self.new_slide()
        self.frame(slide, data["title"], self.tags["hook"])
        question = (data.get("bullets") or [""])[0]
        panel = self.box(slide, MARGIN + Inches(0.8), Inches(2.3), W - 2 * MARGIN - Inches(1.6), Inches(3.2), SOFT, name="Question")
        self.label_in(panel, question, size=32, color=INK)
        self.finish(slide, data)

    def check_slide(self, data: dict):
        slide = self.new_slide()
        check = data["check"]
        self.frame(slide, data["title"] or self.tags["check"])
        self.text(slide, MARGIN, Inches(1.75), W - 2 * MARGIN, Inches(1.3), check["question"], 26, bold=True, name="Question")
        options = check["options"]
        cols = 2 if len(options) > 2 else len(options)
        gap = Inches(0.3)
        bw = (W - 2 * MARGIN - gap * (cols - 1)) / cols
        bh = Inches(1.2)
        rows = math.ceil(len(options) / cols)
        for i, option in enumerate(options):
            r, c = divmod(i, cols)
            x, y = self.mirror(MARGIN + c * (bw + gap), bw), Inches(3.1) + r * (bh + Inches(0.22))
            b = self.box(slide, x, y, bw, bh, WHITE, line=LINE, name=f"Option {'ABCDE'[i]}")
            self.label_in(b, f"{self.letter(i)}  {option}", size=20, align=PP_ALIGN.LEFT)
            if self.animate and i == check["answer_index"]:
                # The answer: a green copy of the right option that appears on the teacher's click.
                right = self.box(slide, x, y, bw, bh, GREEN_SOFT, line=GREEN, name="Correct answer")
                right.line.width = Pt(2.5)
                self.label_in(right, f"✓  {self.letter(i)}  {option}", size=20, color=GREEN, align=PP_ALIGN.LEFT)
                self.click(self.shape(right))
        if self.animate and check.get("explanation"):
            y = Inches(3.1) + rows * (bh + Inches(0.22))
            why = self.text(slide, MARGIN, y, W - 2 * MARGIN, Inches(0.8), check["explanation"], 18, color=GREEN, name="Explanation")
            self.also(self.shape(why))
        self.finish(slide, data)

    # ------------------------------------------------------------ diagrams

    def diagram_slide(self, data: dict):
        slide = self.new_slide()
        d = data["diagram"]
        self.frame(slide, data["title"])
        top = Inches(1.8)
        if data.get("bullets"):
            self.text(slide, MARGIN, top, W - 2 * MARGIN, Inches(0.6), "  ·  ".join(data["bullets"][:2]), 17, color=MUTED,
                      name="Caption")
            top = Inches(2.45)
        area = (top, H - top - Inches(0.75))
        getattr(self, f"_d_{d['type']}")(slide, d, *area)
        self.finish(slide, data)

    def _d_flow(self, slide, d, top, area_h):
        items, n = d["items"], len(d["items"])
        gap = Inches(0.45)
        bw = (W - 2 * MARGIN - gap * (n - 1)) / n
        bh = min(area_h, Inches(2.2))
        y = top + (area_h - bh) / 2
        for i, item in enumerate(items):
            x = self.mirror(MARGIN + i * (bw + gap), bw)
            b = self.box(slide, x, y, bw, bh, SOFT, line=BLUE, name=f"Step {i + 1}")
            self.label_in(b, item["label"], item["detail"], size=20 if n <= 4 else 18)
            if i == 0:
                self.click(self.shape(b))
                continue
            prev_edge = MARGIN + i * (bw + gap) - gap
            x1, x2 = prev_edge + Inches(0.05), prev_edge + gap - Inches(0.05)
            if self.rtl:
                x1, x2 = W - x1, W - x2
            arrow = self.connector(slide, x1, y + bh / 2, x2, y + bh / 2)
            self.click(self.line(arrow), self.shape(b))

    def _d_cycle(self, slide, d, top, area_h):
        items, n = d["items"], len(d["items"])
        cx, cy = W / 2, top + area_h / 2
        rx, ry = Inches(4.2), area_h / 2 - Inches(0.65)
        bw, bh = Inches(2.7), Inches(1.15)
        centers, boxes = [], []
        sign = -1 if self.rtl else 1  # Urdu cycles run anticlockwise
        for i, item in enumerate(items):
            angle = -math.pi / 2 + sign * 2 * math.pi * i / n
            x, y = cx + rx * math.cos(angle), cy + ry * math.sin(angle)
            centers.append((x, y))
            b = self.box(slide, x - bw / 2, y - bh / 2, bw, bh, SOFT, line=BLUE, name=f"Stage {i + 1}")
            self.label_in(b, item["label"], item["detail"], size=17)
            boxes.append(b)

        def arrow(i):
            (x1, y1), (x2, y2) = centers[i], centers[(i + 1) % n]
            dx, dy = x2 - x1, y2 - y1
            return self.connector(slide, x1 + dx * 0.32, y1 + dy * 0.32, x2 - dx * 0.32, y2 - dy * 0.32)

        self.click(self.shape(boxes[0]))
        for i in range(1, n):
            self.click(self.line(arrow(i - 1)), self.shape(boxes[i]))
        self.click(self.line(arrow(n - 1)))  # back to the start: the loop closes

    def _d_timeline(self, slide, d, top, area_h):
        items, n = d["items"], len(d["items"])
        y_line = top + area_h / 2
        self.connector(slide, MARGIN, y_line, W - MARGIN, y_line, arrow=not self.rtl, color=BLUE, width=3)
        step = (W - 2 * MARGIN) / n
        for i, item in enumerate(items):
            cx = self.mirror(MARGIN + step * (i + 0.5), 0)
            dot = self.box(slide, cx - Inches(0.16), y_line - Inches(0.16), Inches(0.32), Inches(0.32), ACCENT,
                           shape=MSO_SHAPE.OVAL, name=f"Point {i + 1}")
            y = y_line - Inches(1.95) if i % 2 == 0 else y_line + Inches(0.35)
            card = self.box(slide, cx - step / 2 + Inches(0.08), y, step - Inches(0.16), Inches(1.6), SOFT, name=f"Event {i + 1}")
            self.label_in(card, item["label"], item["detail"], size=17)
            self.click(self.shape(dot), self.shape(card))

    def _two_columns(self, slide, sides, top, area_h, colors):
        gap = Inches(0.4)
        cw = (W - 2 * MARGIN - gap) / 2
        longest = max(len(s["points"]) for s in sides)
        body_h = min(area_h - Inches(0.9), Inches(0.7) + Inches(0.6) * longest)
        for i, side in enumerate(sides):
            x = self.mirror(MARGIN + i * (cw + gap), cw)
            head = self.box(slide, x, top, cw, Inches(0.75), colors[i][0], name=f"Heading {i + 1}")
            self.label_in(head, side["label"], size=20, color=WHITE)
            body = self.box(slide, x, top + Inches(0.9), cw, body_h, colors[i][1], name=f"Column {i + 1}")
            self.list_in(body, side["points"], 20)
            self.click(self.shape(head), self.shape(body))

    def _d_compare(self, slide, d, top, area_h):
        self._two_columns(slide, (d["left"], d["right"]), top, area_h, ((BLUE, SOFT), (ACCENT, ACCENT_SOFT)))

    def _d_venn(self, slide, d, top, area_h):
        dia = min(area_h - Inches(0.6), Inches(4.6))
        overlap = dia * 0.34
        total = 2 * dia - overlap
        x0 = (W - total) / 2
        y0 = top + Inches(0.55)
        colors = ((BLUE, SOFT), (ACCENT, ACCENT_SOFT))
        sides = (d["left"], d["right"])
        for i in range(2):
            x = self.mirror(x0 + i * (dia - overlap), dia)
            circle = self.box(slide, x, y0, dia, dia, colors[i][0], shape=MSO_SHAPE.OVAL, name=f"Circle {i + 1}", alpha=0.16)
            circle.line.color.rgb = colors[i][0]
            circle.line.width = Pt(2)
            label = self.text(slide, x, top, dia, Inches(0.5), sides[i]["label"], 20, bold=True, color=colors[i][0],
                              align=PP_ALIGN.CENTER, name=f"Label {i + 1}")
            inner_w = dia - overlap - Inches(0.35)
            ix = self.mirror(x0 + i * (dia - overlap) + (Inches(0.3) if i == 0 else overlap + Inches(0.05)), inner_w)
            points = self.text(slide, ix, y0 + dia * 0.22, inner_w, dia * 0.6, "", 15, name=f"Only {i + 1}")
            self.list_in(points, sides[i]["points"], 15)
            self.click(self.shape(circle), self.shape(label), self.shape(points))
        mid_w = overlap + Inches(0.1)
        mid = self.text(slide, x0 + dia - overlap - Inches(0.05), y0 + dia * 0.3, mid_w, dia * 0.45, "", 14, name="Both")
        tf = mid.text_frame
        self._para(tf.paragraphs[0], self.tags["both"], 14, bold=True, align=PP_ALIGN.CENTER)
        for item in d["both"]:
            self._para(tf.add_paragraph(), item, 13, align=PP_ALIGN.CENTER)
        self.click(self.shape(mid))

    def _d_tree(self, slide, d, top, area_h):
        kids = d["children"]
        n = len(kids)
        root_w, root_h = Inches(3.4), Inches(0.75)
        root = self.box(slide, (W - root_w) / 2, top, root_w, root_h, BLUE, name="Root")
        self.label_in(root, d["root"], size=20, color=WHITE)
        self.click(self.shape(root))
        gap = Inches(0.3)
        cw = (W - 2 * MARGIN - gap * (n - 1)) / n
        child_y, child_h = top + Inches(1.35), Inches(0.8)
        max_leaves = max((len(k["children"]) for k in kids), default=0)
        leaf_top = child_y + child_h + Inches(0.3)
        leaf_h = max(Inches(0.35), min(Inches(0.6), (top + area_h - leaf_top) / max(max_leaves, 1) - Inches(0.1))) if max_leaves else 0
        bus_y = top + root_h + Inches(0.3)
        for i, kid in enumerate(kids):
            x = self.mirror(MARGIN + i * (cw + gap), cw)
            cx = x + cw / 2
            # elbow from the root: down, across, down
            parts = [self.connector(slide, W / 2, top + root_h, W / 2, bus_y, arrow=False, color=LINE, width=2),
                     self.connector(slide, W / 2, bus_y, cx, bus_y, arrow=False, color=LINE, width=2),
                     self.connector(slide, cx, bus_y, cx, child_y, color=LINE, width=2)]
            child = self.box(slide, x, child_y, cw, child_h, SOFT, line=BLUE, name=f"Branch {i + 1}")
            self.label_in(child, kid["label"], size=17)
            targets = [*(self.line(p) for p in parts), self.shape(child)]
            for j, leaf in enumerate(kid["children"]):
                ly = leaf_top + j * (leaf_h + Inches(0.1))
                lb = self.box(slide, x + Inches(0.2), ly, cw - Inches(0.4), leaf_h, WHITE, line=LINE, name=f"Leaf {i + 1}.{j + 1}")
                self.label_in(lb, leaf["label"], size=14)
                targets.append(self.shape(lb))
            self.click(*targets)

    def _d_mindmap(self, slide, d, top, area_h):
        branches, n = d["branches"], len(d["branches"])
        cx, cy = W / 2, top + area_h / 2
        cw, ch = Inches(3.0), Inches(1.25)
        center = self.box(slide, cx - cw / 2, cy - ch / 2, cw, ch, BLUE, shape=MSO_SHAPE.OVAL, name="Centre")
        self.label_in(center, d["center"], size=20, color=WHITE)
        self.click(self.shape(center))
        rx, ry = Inches(4.3), area_h / 2 - Inches(0.6)
        bw, bh = Inches(2.9), Inches(1.05)
        sign = -1 if self.rtl else 1
        for i, b in enumerate(branches):
            angle = -math.pi / 2 + sign * 2 * math.pi * i / n
            x, y = cx + rx * math.cos(angle), cy + ry * math.sin(angle)
            line = self.connector(slide, cx + (cw / 2) * math.cos(angle), cy + (ch / 2) * math.sin(angle),
                                  x - (bw / 2.4) * math.cos(angle), y - (bh / 2.2) * math.sin(angle), arrow=False, color=LINE, width=2.5)
            box = self.box(slide, x - bw / 2, y - bh / 2, bw, bh, TEAL_SOFT, line=TEAL, name=f"Branch {i + 1}")
            self.label_in(box, b["label"], b["detail"], size=16)
            self.click(self.line(line), self.shape(box))

    def _d_cause_effect(self, slide, d, top, area_h):
        causes, n = d["causes"], len(d["causes"])
        cw, gap = Inches(4.6), Inches(0.2)
        ch = min(Inches(1.1), (area_h - gap * (n - 1)) / n)
        block = n * ch + (n - 1) * gap
        y0 = top + (area_h - block) / 2
        ew, eh = Inches(4.0), Inches(1.8)
        ex = W - MARGIN - ew
        ey = top + (area_h - eh) / 2
        effect = self.box(slide, self.mirror(ex, ew), ey, ew, eh, ACCENT, name="Effect")
        self.label_in(effect, d["effect"]["label"], d["effect"]["detail"], size=22, color=WHITE, detail_color=WHITE)
        for i, c in enumerate(causes):
            y = y0 + i * (ch + gap)
            b = self.box(slide, self.mirror(MARGIN, cw), y, cw, ch, SOFT, line=BLUE, name=f"Cause {i + 1}")
            self.label_in(b, c["label"], c["detail"], size=17)
            x1, x2 = MARGIN + cw + Inches(0.05), ex - Inches(0.08)
            if self.rtl:
                x1, x2 = W - x1, W - x2
            arrow = self.connector(slide, x1, y + ch / 2, x2, ey + eh / 2)
            self.click(self.shape(b), self.line(arrow))
        self.click(self.shape(effect))

    def _d_ipo(self, slide, d, top, area_h):
        t = self.tags
        gap = Inches(0.7)
        col = (W - 2 * MARGIN - 2 * gap) / 3
        h = min(area_h, Inches(3.6))
        y = top + (area_h - h) / 2
        cols = [(d["inputs"], t["in"], SOFT, BLUE), (None, None, None, None), (d["outputs"], t["out"], GREEN_SOFT, GREEN)]
        shapes = []
        for i, (items, head, fill, edge) in enumerate(cols):
            x = self.mirror(MARGIN + i * (col + gap), col)
            if items is None:
                p = self.box(slide, x, y + h * 0.2, col, h * 0.6, ACCENT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="Process")
                self.label_in(p, d["process"], size=22, color=WHITE)
                shapes.append(p)
                continue
            b = self.box(slide, x, y, col, h, fill, line=edge, name=head)
            tf = b.text_frame
            tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.MIDDLE
            tf.auto_size = MSO_AUTO_SIZE.NONE
            self._para(tf.paragraphs[0], head, 16, bold=True, color=edge, align=PP_ALIGN.CENTER)
            for item in items:
                self._para(tf.add_paragraph(), item, 18, align=PP_ALIGN.CENTER)
            shapes.append(b)
        self.click(self.shape(shapes[0]))
        for i in (1, 2):
            x1, x2 = MARGIN + i * (col + gap) - gap + Inches(0.08), MARGIN + i * (col + gap) - Inches(0.08)
            if self.rtl:
                x1, x2 = W - x1, W - x2
            arrow = self.connector(slide, x1, y + h / 2, x2, y + h / 2, width=3)
            self.click(self.line(arrow), self.shape(shapes[i]))

    def _d_table(self, slide, d, top, area_h):
        columns, rows = d["columns"], d["rows"]
        row_h = min(Inches(0.85), area_h / (len(rows) + 1))
        frame = slide.shapes.add_table(len(rows) + 1, len(columns), int(MARGIN), int(top), int(W - 2 * MARGIN),
                                       int(row_h * (len(rows) + 1)))
        frame.name = "Table"
        table = frame.table
        if self.rtl:
            table._tbl.tblPr.set("rtl", "1")
        for c, heading in enumerate(columns):
            cell = table.cell(0, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = BLUE
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            self._para(cell.text_frame.paragraphs[0], heading, 20, bold=True, color=WHITE)
        for r, row in enumerate(rows, start=1):
            for c, value in enumerate(row):
                cell = table.cell(r, c)
                cell.fill.solid()
                cell.fill.fore_color.rgb = SOFT if r % 2 else WHITE
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                self._para(cell.text_frame.paragraphs[0], value, 18 if len(value) < 40 else 15, bold=(c == 0))
        # Tables appear whole (PowerPoint can't build a table row by row).

    def _d_chart(self, slide, d, top, area_h):
        data = CategoryChartData()
        data.categories = d["labels"]
        data.add_series(d.get("unit") or d.get("title") or "Value", d["values"])
        kind = XL_CHART_TYPE.LINE_MARKERS if d["chart"] == "line" else XL_CHART_TYPE.COLUMN_CLUSTERED
        frame = slide.shapes.add_chart(kind, int(MARGIN), int(top), int(W - 2 * MARGIN), int(area_h), data)
        frame.name = "Chart"
        chart = frame.chart
        chart.has_legend = False
        chart.has_title = bool(d.get("title"))
        if chart.has_title:
            chart.chart_title.text_frame.text = d["title"] + (f" ({d['unit']})" if d.get("unit") else "")
            chart.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(18)
        plot = chart.plots[0]
        plot.has_data_labels = True
        labels = plot.data_labels
        labels.font.size = Pt(14)
        labels.show_value = True  # (number_format_is_linked makes a file PowerPoint refuses to open)
        if d["chart"] != "line":
            labels.position = XL_LABEL_POSITION.OUTSIDE_END
            plot.gap_width = 80
        series = plot.series[0]
        if d["chart"] == "line":
            series.format.line.color.rgb = BLUE
            series.format.line.width = Pt(3)
        else:
            series.format.fill.solid()
            series.format.fill.fore_color.rgb = BLUE
        chart.category_axis.tick_labels.font.size = Pt(14)
        chart.value_axis.tick_labels.font.size = Pt(12)
        chart.value_axis.major_gridlines.format.line.color.rgb = LINE
        self.click(Target(frame, kind="graphic"))

    def add(self, data: dict):
        kind = data["kind"]
        if kind == "title":
            self.title_slide(data)
        elif kind == "hook" and data.get("bullets"):
            self.hook_slide(data)
        elif kind == "check" and data.get("check"):
            self.check_slide(data)
        elif kind == "diagram" and data.get("diagram"):
            self.diagram_slide(data)
        else:
            tag = {"example": self.tags["example"], "mistakes": self.tags["mistakes"]}.get(kind)
            self.bullet_slide(data, tag)

    def bytes(self) -> bytes:
        out = io.BytesIO()
        self.prs.save(out)
        return out.getvalue()


def build_pptx(content: dict, meta: dict) -> bytes:
    deck = _Deck(meta)
    deck.prs.core_properties.title = meta.get("title", "")
    deck.prs.core_properties.subject = meta.get("subject") or ""
    for slide in content.get("slides", []):
        deck.add(slide)
    return deck.bytes()
