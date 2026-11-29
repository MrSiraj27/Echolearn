"""Lecture Studio: slide cleaning, the source check, the lesson plan, the handout, the exports
and the teacher-only guard. Side-effect free: no database, no network, no LLM.

Run from the backend folder:  python -m unittest discover -s tests -v
"""
import io
import unittest
import zipfile
from types import SimpleNamespace

from fastapi import HTTPException

from app.lectures.docx_export import build_handout_docx, build_teacher_pack_docx
from app.lectures.pptx_export import build_pptx
from app.lectures.routes import require_teacher
from app.rag import lecture_generator as gen

MATERIAL = [
    {"id": "m1", "text": "Photosynthesis uses light, water and carbon dioxide to make glucose. Oxygen is released. "
                         "The optimum temperature is about 25 to 35 degrees Celsius.",
     "filename": "notes.txt", "ref": "p.1", "doc_id": "d1", "page": 1, "time": None},
    {"id": "m2", "text": "Chlorophyll in the chloroplasts absorbs red and blue light and reflects green light.",
     "filename": "notes.txt", "ref": "p.2", "doc_id": "d1", "page": 2, "time": None},
]
BY_ID = {m["id"]: m for m in MATERIAL}


def slide(**kw):
    base = {"kind": "concept", "title": "Photosynthesis", "bullets": ["Plants use light, water and carbon dioxide",
                                                                       "Glucose is made and oxygen is released"],
            "notes": {"say": "Say this.", "minutes": 3, "questions": [{"q": "Why?", "a": "Because."}]},
            "source_ids": ["m1"], "section": "What is photosynthesis"}
    base.update(kw)
    return gen.clean_slide(base, BY_ID)


def lecture_content(language="en"):
    slides = [
        gen.clean_slide({"kind": "title", "title": "Photosynthesis", "subtitle": "Biology · 30 min", "notes": {"minutes": 1}}, BY_ID),
        gen.clean_slide({"kind": "objectives", "title": "Objectives", "bullets": ["Explain photosynthesis"], "notes": {"minutes": 1}}, BY_ID),
        gen.clean_slide({"kind": "hook", "title": "Think", "bullets": ["Why are leaves green?"], "notes": {"minutes": 2}}, BY_ID),
        slide(),
        slide(kind="example", title="Example", example="A plant on a window sill grows towards the light."),
        slide(kind="diagram", title="Flow", bullets=[], diagram={"type": "flow", "items": [
            {"label": "Light", "detail": "absorbed by chlorophyll"}, {"label": "Glucose", "detail": "made in the leaf"}]},
              source_ids=["m1", "m2"]),
        slide(kind="diagram", title="Compare", bullets=[], diagram={"type": "compare", "left": {"label": "Light", "points": ["energy"]},
                                                                    "right": {"label": "Water", "points": ["from roots"]}}),
        slide(kind="check", title="Quick check", bullets=[], check={"question": "What is released?", "options": ["Oxygen", "Glucose", "Water", "Soil"],
                                                                     "answer_index": 0, "explanation": "Oxygen is a by-product."}),
        gen.clean_slide({"kind": "summary", "title": "Summary", "bullets": ["Plants make glucose"], "notes": {"minutes": 2}}, BY_ID),
    ]
    content = {"title": "Photosynthesis", "objectives": ["Explain photosynthesis"], "slides": slides,
               "quiz": [{"question": "Q?", "options": ["a", "b", "c", "d"], "answer_index": 2, "explanation": "e"}],
               "homework": [{"task": "Draw a leaf", "marks": 5, "guide": "Labels chloroplasts"}],
               "takeaways": ["Plants make glucose"], "terms": [{"term": "Chlorophyll", "meaning": "Green pigment"}],
               "mistakes": [], "warnings": []}
    return gen.recompute(content, MATERIAL, language, 30)


class CleanSlideTests(unittest.TestCase):
    def test_markdown_and_odd_characters_are_removed(self):
        s = slide(title="**Stop‑1** uses `range()`", bullets=["- stops *before* the end"])
        self.assertEqual(s["title"], "Stop-1 uses range()")
        self.assertEqual(s["bullets"], ["stops before the end"])

    def test_unknown_sources_are_dropped_and_minutes_clamped(self):
        s = slide(source_ids=["m1", "m99"], notes={"say": "x", "minutes": 99})
        self.assertEqual(s["source_ids"], ["m1"])
        self.assertEqual(s["notes"]["minutes"], 20)

    def test_broken_check_slide_is_dropped(self):
        self.assertIsNone(slide(kind="check", check={"question": "Q?", "options": ["a"], "answer_index": 3}))

    def test_diagram_without_items_falls_back_to_concept(self):
        s = slide(kind="diagram", diagram={"type": "flow", "items": []})
        self.assertEqual(s["kind"], "concept")


class SourceCheckTests(unittest.TestCase):
    def test_slide_from_the_material_passes(self):
        self.assertEqual(gen.check_slide(slide(), BY_ID, "en")["status"], "ok")

    def test_invented_number_is_flagged(self):
        result = gen.check_slide(slide(bullets=["Photosynthesis was discovered in 1779 by scientists"]), BY_ID, "en")
        self.assertEqual(result["status"], "review")
        self.assertIn("1779", result["reason"])

    def test_example_values_are_allowed(self):
        s = slide(kind="example", bullets=["Count 3 leaves on 2 plants"])
        self.assertEqual(gen.check_slide(s, BY_ID, "en")["status"], "ok")

    def test_wording_not_in_the_material_is_flagged(self):
        s = slide(bullets=["Mitochondria generate cellular respiration energy", "Ribosomes assemble enzymes quickly"])
        self.assertEqual(gen.check_slide(s, BY_ID, "en")["status"], "review")

    def test_teacher_can_dismiss_a_warning(self):
        s = slide(bullets=["Discovered in 1779"], check_result={"dismissed": True})
        content = {"title": "T", "slides": [s], "quiz": []}
        gen.recompute(content, MATERIAL, "en", 30)
        self.assertEqual(content["review_count"], 0)
        self.assertTrue(content["slides"][0]["check_result"]["dismissed"])


class ComputedPartsTests(unittest.TestCase):
    def test_lesson_plan_fills_the_lecture_exactly(self):
        for duration in (30, 45, 60, 90):
            content = lecture_content()
            plan = gen.build_lesson_plan(content["slides"], duration, "en", len(content["quiz"]))
            self.assertEqual(sum(row["minutes"] for row in plan), duration)
            self.assertEqual(plan[0]["activity"], "Introduction")

    def test_handout_has_section_points_and_terms(self):
        handout = lecture_content()["handout"]
        self.assertEqual(handout["sections"][0]["title"], "What is photosynthesis")
        self.assertEqual(handout["terms"][0]["term"], "Chlorophyll")

    def test_outline_minutes_add_up_to_teaching_time(self):
        sections = [{"minutes": 5}, {"minutes": 30}, {"minutes": 9}]
        gen._fit_minutes(sections, gen.teaching_minutes(45))
        self.assertEqual(sum(s["minutes"] for s in sections), gen.teaching_minutes(45))


class ExportTests(unittest.TestCase):
    META = {"title": "Photosynthesis", "subject": "Biology", "level_label": "Secondary", "duration": 30}

    def test_pptx_has_every_slide_with_notes(self):
        for language in ("en", "ur"):
            data = build_pptx(lecture_content(language), {**self.META, "language": language})
            names = zipfile.ZipFile(io.BytesIO(data)).namelist()
            self.assertEqual(len([n for n in names if n.startswith("ppt/slides/slide") and n.endswith(".xml")]), 9)
            self.assertTrue(any(n.startswith("ppt/notesSlides/") for n in names))

    def test_word_files_build(self):
        for build in (build_teacher_pack_docx, build_handout_docx):
            for language in ("en", "ur", "roman_ur"):
                data = build(lecture_content(language), {**self.META, "language": language})
                self.assertTrue(zipfile.is_zipfile(io.BytesIO(data)))

    def test_handout_hides_the_answers(self):
        data = build_handout_docx(lecture_content(), {**self.META, "language": "en"})
        xml = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode()
        self.assertNotIn("Marking guide", xml)
        self.assertNotIn("Labels chloroplasts", xml)


class TeacherGuardTests(unittest.TestCase):
    def test_non_teacher_is_refused(self):
        with self.assertRaises(HTTPException) as ctx:
            require_teacher(SimpleNamespace(is_teacher=False))
        self.assertEqual(ctx.exception.status_code, 403)

    def test_teacher_is_allowed(self):
        user = SimpleNamespace(is_teacher=True)
        self.assertIs(require_teacher(user), user)


if __name__ == "__main__":
    unittest.main()


class DiagramTypeTests(unittest.TestCase):
    from app.rag import lecture_diagrams as diagrams  # noqa: E402

    GOOD = {
        "venn": {"type": "venn", "left": {"label": "A", "points": ["x"]}, "right": {"label": "B", "points": ["y"]}, "both": ["z"]},
        "tree": {"type": "tree", "root": "Life", "children": [{"label": "Plants", "children": [{"label": "Moss"}]}, {"label": "Animals"}]},
        "mindmap": {"type": "mindmap", "center": "Leaf", "branches": [{"label": "a"}, {"label": "b"}, {"label": "c"}]},
        "cause_effect": {"type": "cause_effect", "causes": [{"label": "Light"}, {"label": "CO2"}], "effect": {"label": "Faster"}},
        "ipo": {"type": "ipo", "inputs": ["Light"], "process": "Photosynthesis", "outputs": ["Glucose"]},
        "table": {"type": "table", "columns": ["Factor", "Effect"], "rows": [["Light", "Faster"], ["Heat", "Faster to 35"]]},
        "chart": {"type": "chart", "chart": "bar", "title": "Rate", "labels": ["10", "25"], "values": ["20", 70.0], "unit": "%"},
    }

    def test_every_new_type_is_kept(self):
        for name, raw in self.GOOD.items():
            d = self.diagrams.clean(raw, gen._text)
            self.assertIsNotNone(d, name)
            self.assertTrue(self.diagrams.lines(d), name)
        self.assertEqual(self.diagrams.clean(self.GOOD["chart"], gen._text)["values"], [20, 70])

    def test_incomplete_diagrams_are_refused(self):
        self.assertIsNone(self.diagrams.clean({"type": "chart", "labels": ["a", "b"], "values": [1, "x"]}, gen._text))
        self.assertIsNone(self.diagrams.clean({"type": "tree", "root": "R", "children": [{"label": "only one"}]}, gen._text))
        self.assertIsNone(self.diagrams.clean({"type": "venn", "left": {"label": "A", "points": ["x"]}, "right": {"label": "B", "points": ["y"]}}, gen._text))

    def test_a_half_edited_diagram_keeps_its_slide(self):
        s = slide(kind="diagram", title="Kept", bullets=[], diagram={"type": "table", "columns": ["only"], "rows": []})
        self.assertEqual((s["kind"], s["title"]), ("concept", "Kept"))

    def test_chart_numbers_are_source_checked(self):
        s = slide(kind="diagram", bullets=[], diagram={"type": "chart", "chart": "bar", "title": "Rate", "labels": ["a", "b"], "values": [25, 99]})
        result = gen.check_slide(s, BY_ID, "en")
        self.assertEqual(result["status"], "review")
        self.assertIn("99", result["reason"])

    def test_every_type_exports_with_animations(self):
        slides = [slide(kind="diagram", title=n, bullets=[], diagram=d) for n, d in self.GOOD.items()]
        content = {"title": "T", "slides": slides, "quiz": [], "takeaways": [], "terms": [], "homework": []}
        gen.recompute(content, MATERIAL, "en", 30)
        for language in ("en", "ur"):
            data = build_pptx(content, {"title": "T", "duration": 30, "language": language})
            zf = zipfile.ZipFile(io.BytesIO(data))
            animated = [n for n in zf.namelist() if n.startswith("ppt/slides/slide") and b"<p:timing" in zf.read(n)]
            self.assertEqual(len(animated), len(slides) - 1)  # the table appears whole
        plain = build_pptx(content, {"title": "T", "duration": 30, "language": "en", "animate": False})
        zf = zipfile.ZipFile(io.BytesIO(plain))
        self.assertFalse(any(b"<p:timing" in zf.read(n) for n in zf.namelist() if n.startswith("ppt/slides/slide")))
