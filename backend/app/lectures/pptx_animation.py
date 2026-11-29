"""Click-by-click entrance animations and slide transitions for python-pptx slides.

python-pptx can't write animations, so this writes the slide's <p:timing> XML directly: one
"on click" step per group of shapes, each shape fading in. A step can target a whole shape
or a single paragraph of a text box (so bullets appear one at a time). The result is
ordinary PowerPoint animation the teacher can change in the Animation pane.
"""

from lxml import etree

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
FADE_MS = 500


class Target:
    """A whole shape, or one paragraph of it (`paragraph` is 0-based)."""

    def __init__(self, shape, paragraph: int | None = None, kind: str = "shape"):
        self.shape_id = shape.shape_id
        self.paragraph = paragraph
        self.kind = kind  # "shape" | "text" (paragraph build) | "graphic" (chart) | "line" (connector)


def _target_xml(t: Target) -> str:
    if t.paragraph is None:
        return f'<p:spTgt spid="{t.shape_id}"/>'
    return f'<p:spTgt spid="{t.shape_id}"><p:txEl><p:pRg st="{t.paragraph}" end="{t.paragraph}"/></p:txEl></p:spTgt>'


def _effect(t: Target, ids: list[int], first: bool) -> str:
    def nid():
        ids[0] += 1
        return ids[0]

    outer, set_id, fade_id = nid(), nid(), nid()
    node = "clickEffect" if first else "withEffect"
    tgt = _target_xml(t)
    return (
        f'<p:par><p:cTn id="{outer}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="{node}">'
        '<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
        f'<p:set><p:cBhvr><p:cTn id="{set_id}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl>{tgt}</p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
        '<p:to><p:strVal val="visible"/></p:to></p:set>'
        f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{fade_id}" dur="{FADE_MS}"/>'
        f'<p:tgtEl>{tgt}</p:tgtEl></p:cBhvr></p:animEffect>'
        '</p:childTnLst></p:cTn></p:par>'
    )


def _build_list(steps: list[list[Target]]) -> str:
    entries: dict[int, str] = {}
    for step in steps:
        for t in step:
            if t.kind == "line" or t.shape_id in entries:
                continue
            if t.kind == "graphic":
                entries[t.shape_id] = f'<p:bldGraphic spid="{t.shape_id}" grpId="0"><p:bldAsOne/></p:bldGraphic>'
            elif t.paragraph is not None:
                entries[t.shape_id] = f'<p:bldP spid="{t.shape_id}" grpId="0" build="p"/>'
            else:
                entries[t.shape_id] = f'<p:bldP spid="{t.shape_id}" grpId="0" animBg="1"/>'
    return "".join(entries.values())


def apply(slide, steps: list[list[Target]], transition: bool = True) -> None:
    """Add a fade transition and one click per step to `slide`."""
    sld = slide._element
    for old in sld.findall(f"{{{P}}}transition") + sld.findall(f"{{{P}}}timing"):
        sld.remove(old)
    ns = f'xmlns:p="{P}" xmlns:a="{A}"'
    if transition:
        sld.append(etree.fromstring(f'<p:transition {ns} spd="med"><p:fade/></p:transition>'))
    steps = [s for s in steps if s]
    if not steps:
        return
    ids = [2]  # 1 = root, 2 = main sequence
    clicks = []
    for step in steps:
        click_id, group_id = ids[0] + 1, ids[0] + 2
        ids[0] += 2
        effects = "".join(_effect(t, ids, first=(i == 0)) for i, t in enumerate(step))
        clicks.append(
            f'<p:par><p:cTn id="{click_id}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>'
            f'<p:par><p:cTn id="{group_id}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
            f"{effects}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>"
        )
    timing = (
        f'<p:timing {ns}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
        '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
        + "".join(clicks)
        + '</p:childTnLst></p:cTn>'
        '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        '</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
        + (f"<p:bldLst>{built}</p:bldLst>" if (built := _build_list(steps)) else "")
        + "</p:timing>"
    )
    sld.append(etree.fromstring(timing))
