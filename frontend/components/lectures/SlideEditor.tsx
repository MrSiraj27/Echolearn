"use client";

import { useState } from "react";
import { Plus, X } from "lucide-react";
import { DIAGRAM_NAMES, Diagram, DiagramSide, KIND_LABELS, Slide } from "@/lib/lectures";

const input =
  "w-full text-sm rounded-lg border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-neutral-900 px-3 py-2 text-neutral-900 dark:text-neutral-100 focus:outline-none focus:ring-2 focus:ring-neutral-900/10";
const label = "block text-xs font-medium text-neutral-600 dark:text-neutral-400 mb-1";
const lines = (text: string) => text.split("\n");
const clean = (items: string[]) => items.map((l) => l.trim()).filter(Boolean);

/** The editable fields of one slide. Bullets are kept as typed (blank lines dropped on save). */
export default function SlideEditor({ slide, onChange }: { slide: Slide; onChange: (slide: Slide) => void }) {
  const set = (patch: Partial<Slide>) => onChange({ ...slide, ...patch });
  const setNotes = (patch: Partial<Slide["notes"]>) => set({ notes: { ...slide.notes, ...patch } });
  const id = slide.id;

  return (
    <div className="space-y-4">
      <div>
        <label htmlFor={`title-${id}`} className={label}>Title</label>
        <input id={`title-${id}`} value={slide.title} maxLength={100} onChange={(e) => set({ title: e.target.value })} dir="auto" className={input} />
      </div>

      {slide.kind === "title" && (
        <div>
          <label htmlFor={`subtitle-${id}`} className={label}>Subtitle</label>
          <input id={`subtitle-${id}`} value={slide.subtitle || ""} onChange={(e) => set({ subtitle: e.target.value })} dir="auto" className={input} />
        </div>
      )}

      {slide.kind !== "title" && slide.kind !== "check" && (
        <div>
          <label htmlFor={`bullets-${id}`} className={label}>
            {slide.kind === "hook" ? "Question to ask the class" : slide.kind === "diagram" ? "Caption (optional, one line each)" : "Points on the slide (one per line)"}
          </label>
          <textarea
            id={`bullets-${id}`}
            rows={slide.kind === "hook" ? 2 : 5}
            value={slide.bullets.join("\n")}
            onChange={(e) => set({ bullets: lines(e.target.value) })}
            dir="auto" className={input}
          />
        </div>
      )}

      {(slide.kind === "concept" || slide.kind === "example") && (
        <div>
          <label htmlFor={`example-${id}`} className={label}>Example box (optional)</label>
          <textarea id={`example-${id}`} rows={3} value={slide.example || ""} onChange={(e) => set({ example: e.target.value })} dir="auto" className={input} />
        </div>
      )}

      {slide.kind === "diagram" && slide.diagram && <DiagramFields diagram={slide.diagram} id={id} onChange={(diagram) => set({ diagram })} />}

      {slide.kind === "check" && slide.check && (
        <div className="space-y-3">
          <div>
            <label htmlFor={`question-${id}`} className={label}>Question</label>
            <input
              id={`question-${id}`}
              value={slide.check.question}
              onChange={(e) => set({ check: { ...slide.check!, question: e.target.value } })}
              dir="auto" className={input}
            />
          </div>
          <fieldset>
            <legend className={label}>Options (select the correct one)</legend>
            <div className="space-y-2">
              {slide.check.options.map((option, i) => (
                <div key={i} className="flex items-center gap-2">
                  <input
                    type="radio"
                    id={`correct-${id}-${i}`}
                    name={`correct-${id}`}
                    checked={slide.check!.answer_index === i}
                    onChange={() => set({ check: { ...slide.check!, answer_index: i } })}
                    aria-label={`Option ${"ABCDE"[i]} is correct`}
                  />
                  <span className="text-xs font-semibold w-4">{"ABCDE"[i]}</span>
                  <input
                    id={`option-${id}-${i}`}
                    value={option}
                    onChange={(e) =>
                      set({ check: { ...slide.check!, options: slide.check!.options.map((o, j) => (j === i ? e.target.value : o)) } })
                    }
                    dir="auto" className={input}
                  />
                </div>
              ))}
            </div>
          </fieldset>
          <div>
            <label htmlFor={`explain-${id}`} className={label}>Why it&apos;s correct</label>
            <input
              id={`explain-${id}`}
              value={slide.check.explanation}
              onChange={(e) => set({ check: { ...slide.check!, explanation: e.target.value } })}
              dir="auto" className={input}
            />
          </div>
        </div>
      )}

      <div className="rounded-xl bg-neutral-50 dark:bg-neutral-900 p-4 space-y-3">
        <p className="text-xs font-semibold text-neutral-800 dark:text-neutral-200">Teacher notes (only you see these)</p>
        <div>
          <label htmlFor={`say-${id}`} className={label}>What to say</label>
          <textarea id={`say-${id}`} rows={5} value={slide.notes.say} onChange={(e) => setNotes({ say: e.target.value })} dir="auto" className={input} />
        </div>
        <div className="flex items-center gap-2">
          <label htmlFor={`minutes-${id}`} className="text-xs font-medium text-neutral-600 dark:text-neutral-400">Minutes on this slide</label>
          <input
            id={`minutes-${id}`}
            type="number"
            min={1}
            max={20}
            value={slide.notes.minutes}
            onChange={(e) => setNotes({ minutes: Math.max(1, Math.min(20, Number(e.target.value) || 1)) })}
            className="w-16 text-sm rounded-lg border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-neutral-900 text-neutral-900 dark:text-neutral-100 px-2 py-1.5 tabular-nums"
          />
        </div>
        <div className="space-y-2">
          <p className={label}>Questions students may ask</p>
          {slide.notes.questions.map((q, i) => (
            <div key={i} className="flex gap-2 items-start">
              <div className="flex-1 space-y-1.5">
                <input
                  id={`q-${id}-${i}`}
                  aria-label="Student question"
                  value={q.q}
                  onChange={(e) => setNotes({ questions: slide.notes.questions.map((x, j) => (j === i ? { ...x, q: e.target.value } : x)) })}
                  dir="auto" className={input}
                />
                <input
                  id={`a-${id}-${i}`}
                  aria-label="Answer"
                  value={q.a}
                  onChange={(e) => setNotes({ questions: slide.notes.questions.map((x, j) => (j === i ? { ...x, a: e.target.value } : x)) })}
                  dir="auto" className={`${input} text-neutral-600`}
                />
              </div>
              <button
                onClick={() => setNotes({ questions: slide.notes.questions.filter((_, j) => j !== i) })}
                aria-label="Remove question"
                className="p-2 text-neutral-400 hover:text-red-600"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
          {slide.notes.questions.length < 3 && (
            <button
              onClick={() => setNotes({ questions: [...slide.notes.questions, { q: "", a: "" }] })}
              className="flex items-center gap-1 text-xs text-neutral-600 dark:text-neutral-400 hover:text-neutral-900"
            >
              <Plus className="h-3 w-3" /> Add a question
            </button>
          )}
        </div>
      </div>
      <p className="text-[11px] text-neutral-400">Slide type: {KIND_LABELS[slide.kind]}</p>
    </div>
  );
}

function Rows({
  items,
  id,
  min,
  max,
  onChange,
}: {
  items: { label: string; detail: string }[];
  id: string;
  min: number;
  max: number;
  onChange: (items: { label: string; detail: string }[]) => void;
}) {
  return (
    <div className="space-y-2">
      {items.map((item, i) => (
        <div key={i} className="flex gap-2">
          <input
            id={`d-label-${id}-${i}`}
            aria-label="Label"
            value={item.label}
            onChange={(e) => onChange(items.map((x, j) => (j === i ? { ...x, label: e.target.value } : x)))}
            dir="auto" className={`${input} w-2/5`}
          />
          <input
            id={`d-detail-${id}-${i}`}
            aria-label="Detail"
            value={item.detail}
            onChange={(e) => onChange(items.map((x, j) => (j === i ? { ...x, detail: e.target.value } : x)))}
            dir="auto" className={input}
          />
          <button
            onClick={() => onChange(items.filter((_, j) => j !== i))}
            disabled={items.length <= min}
            aria-label="Remove"
            className="p-2 text-neutral-400 hover:text-red-600 disabled:opacity-30"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      ))}
      {items.length < max && (
        <button
          onClick={() => onChange([...items, { label: "", detail: "" }])}
          className="flex items-center gap-1 text-xs text-neutral-600 dark:text-neutral-400"
        >
          <Plus className="h-3 w-3" /> Add
        </button>
      )}
    </div>
  );
}

/** A textarea whose text is turned into structure on every change; the typed text is kept as is. */
function TextBlock({
  id,
  labelText,
  hint,
  initial,
  rows = 5,
  onText,
}: {
  id: string;
  labelText: string;
  hint: string;
  initial: string;
  rows?: number;
  onText: (text: string) => void;
}) {
  const [raw, setRaw] = useState(initial);
  return (
    <div>
      <label htmlFor={id} className={label}>{labelText}</label>
      <textarea
        id={id}
        rows={rows}
        value={raw}
        onChange={(e) => {
          setRaw(e.target.value);
          onText(e.target.value);
        }}
        dir="auto" className={`${input} font-mono text-[13px]`}
      />
      <p className="text-[11px] text-neutral-400 mt-1">{hint}</p>
    </div>
  );
}

function SideFields({ side, which, id, onChange }: { side: DiagramSide; which: string; id: string; onChange: (s: DiagramSide) => void }) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={`${which}-label-${id}`} className={label}>{which === "left" ? "Left" : "Right"}</label>
      <input id={`${which}-label-${id}`} value={side.label} onChange={(e) => onChange({ ...side, label: e.target.value })} dir="auto" className={input} />
      <textarea
        id={`${which}-points-${id}`}
        aria-label={`${which} points`}
        rows={4}
        value={side.points.join("\n")}
        onChange={(e) => onChange({ ...side, points: lines(e.target.value) })}
        dir="auto" className={input}
      />
    </div>
  );
}

const TYPE_HINTS: Partial<Record<Diagram["type"], string>> = {
  flow: "Steps in order",
  cycle: "Stages of the cycle, in order",
  timeline: "Events in time order",
  mindmap: "Branches around the centre",
  cause_effect: "Causes",
};

function splitOnce(line: string, sep: RegExp): [string, string] {
  const m = sep.exec(line);
  return m ? [line.slice(0, m.index), line.slice(m.index + m[0].length)] : [line, ""];
}

function DiagramFields({ diagram, id, onChange }: { diagram: Diagram; id: string; onChange: (d: Diagram) => void }) {
  const heading = <p className="text-xs font-semibold text-neutral-800 dark:text-neutral-200">{DIAGRAM_NAMES[diagram.type]}</p>;
  switch (diagram.type) {
    case "flow":
    case "cycle":
    case "timeline":
      return (
        <div className="space-y-2">
          {heading}
          <p className={label}>{TYPE_HINTS[diagram.type]}</p>
          <Rows items={diagram.items} id={id} min={2} max={6} onChange={(items) => onChange({ ...diagram, items })} />
        </div>
      );
    case "compare":
    case "venn":
      return (
        <div className="space-y-3">
          {heading}
          <div className="grid sm:grid-cols-2 gap-3">
            <SideFields side={diagram.left} which="left" id={id} onChange={(left) => onChange({ ...diagram, left })} />
            <SideFields side={diagram.right} which="right" id={id} onChange={(right) => onChange({ ...diagram, right })} />
          </div>
          {diagram.type === "venn" && (
            <div>
              <label htmlFor={`both-${id}`} className={label}>In both (one per line)</label>
              <textarea id={`both-${id}`} rows={3} value={diagram.both.join("\n")} onChange={(e) => onChange({ ...diagram, both: lines(e.target.value) })} dir="auto" className={input} />
            </div>
          )}
        </div>
      );
    case "tree":
      return (
        <div className="space-y-3">
          {heading}
          <div>
            <label htmlFor={`root-${id}`} className={label}>Top</label>
            <input id={`root-${id}`} value={diagram.root} onChange={(e) => onChange({ ...diagram, root: e.target.value })} dir="auto" className={input} />
          </div>
          <TextBlock
            id={`tree-${id}`}
            labelText="Branches"
            hint="One branch per line, like  Branch: item, item, item"
            initial={diagram.children.map((c) => `${c.label}: ${c.children.map((g) => g.label).join(", ")}`).join("\n")}
            onText={(text) =>
              onChange({
                ...diagram,
                children: lines(text)
                  .filter((l) => l.trim())
                  .map((l) => {
                    const [head, rest] = splitOnce(l, /:/);
                    return { label: head.trim(), children: rest.split(",").map((x) => x.trim()).filter(Boolean).map((x) => ({ label: x })) };
                  }),
              })
            }
          />
        </div>
      );
    case "mindmap":
      return (
        <div className="space-y-3">
          {heading}
          <div>
            <label htmlFor={`center-${id}`} className={label}>Centre</label>
            <input id={`center-${id}`} value={diagram.center} onChange={(e) => onChange({ ...diagram, center: e.target.value })} dir="auto" className={input} />
          </div>
          <p className={label}>{TYPE_HINTS.mindmap}</p>
          <Rows items={diagram.branches} id={id} min={3} max={6} onChange={(branches) => onChange({ ...diagram, branches })} />
        </div>
      );
    case "cause_effect":
      return (
        <div className="space-y-3">
          {heading}
          <p className={label}>{TYPE_HINTS.cause_effect}</p>
          <Rows items={diagram.causes} id={id} min={2} max={5} onChange={(causes) => onChange({ ...diagram, causes })} />
          <p className={label}>Result</p>
          <Rows items={[diagram.effect]} id={`${id}-effect`} min={1} max={1} onChange={([effect]) => onChange({ ...diagram, effect })} />
        </div>
      );
    case "ipo":
      return (
        <div className="space-y-3">
          {heading}
          <div className="grid sm:grid-cols-3 gap-3">
            <div>
              <label htmlFor={`in-${id}`} className={label}>In (one per line)</label>
              <textarea id={`in-${id}`} rows={4} value={diagram.inputs.join("\n")} onChange={(e) => onChange({ ...diagram, inputs: lines(e.target.value) })} dir="auto" className={input} />
            </div>
            <div>
              <label htmlFor={`process-${id}`} className={label}>What happens</label>
              <input id={`process-${id}`} value={diagram.process} onChange={(e) => onChange({ ...diagram, process: e.target.value })} dir="auto" className={input} />
            </div>
            <div>
              <label htmlFor={`out-${id}`} className={label}>Out (one per line)</label>
              <textarea id={`out-${id}`} rows={4} value={diagram.outputs.join("\n")} onChange={(e) => onChange({ ...diagram, outputs: lines(e.target.value) })} dir="auto" className={input} />
            </div>
          </div>
        </div>
      );
    case "table":
      return (
        <div className="space-y-2">
          {heading}
          <TextBlock
            id={`table-${id}`}
            labelText="Table"
            hint="First line is the headings. Separate cells with |"
            initial={[diagram.columns, ...diagram.rows].map((r) => r.join(" | ")).join("\n")}
            rows={6}
            onText={(text) => {
              const [head = [], ...body] = lines(text)
                .filter((l) => l.trim())
                .map((l) => l.split("|").map((c) => c.trim()));
              onChange({ ...diagram, columns: head, rows: body.map((r) => head.map((_, i) => r[i] || "")) });
            }}
          />
        </div>
      );
    case "chart":
      return (
        <div className="space-y-3">
          {heading}
          <div className="grid sm:grid-cols-3 gap-3">
            <div>
              <label htmlFor={`chart-kind-${id}`} className={label}>Chart</label>
              <select
                id={`chart-kind-${id}`}
                value={diagram.chart}
                onChange={(e) => onChange({ ...diagram, chart: e.target.value === "line" ? "line" : "bar" })}
                className={input}
              >
                <option value="bar">Bars</option>
                <option value="line">Line</option>
              </select>
            </div>
            <div>
              <label htmlFor={`chart-title-${id}`} className={label}>Chart title</label>
              <input id={`chart-title-${id}`} value={diagram.title} onChange={(e) => onChange({ ...diagram, title: e.target.value })} dir="auto" className={input} />
            </div>
            <div>
              <label htmlFor={`chart-unit-${id}`} className={label}>Unit</label>
              <input id={`chart-unit-${id}`} value={diagram.unit} onChange={(e) => onChange({ ...diagram, unit: e.target.value })} dir="auto" className={input} />
            </div>
          </div>
          <TextBlock
            id={`chart-${id}`}
            labelText="Values"
            hint="One per line, like  label: number. Use only numbers from your material."
            initial={diagram.labels.map((l, i) => `${l}: ${diagram.values[i]}`).join("\n")}
            onText={(text) => {
              const pairs = lines(text)
                .map((l) => {
                  const at = l.lastIndexOf(":");
                  return at < 0 ? null : ([l.slice(0, at).trim(), l.slice(at + 1).trim()] as const);
                })
                .filter((p): p is readonly [string, string] => !!p && !!p[0] && p[1] !== "" && !Number.isNaN(Number(p[1])));
              onChange({ ...diagram, labels: pairs.map((p) => p[0]), values: pairs.map((p) => Number(p[1])) });
            }}
          />
        </div>
      );
  }
}

/** Slide as sent to the server: blank lines and empty rows removed. */
export function tidySlide(slide: Slide): Slide {
  const d = slide.diagram;
  let diagram: Diagram | undefined = d;
  if (d) {
    switch (d.type) {
      case "flow":
      case "cycle":
      case "timeline":
        diagram = { ...d, items: d.items.filter((x) => x.label.trim()) };
        break;
      case "compare":
        diagram = { ...d, left: { ...d.left, points: clean(d.left.points) }, right: { ...d.right, points: clean(d.right.points) } };
        break;
      case "venn":
        diagram = { ...d, left: { ...d.left, points: clean(d.left.points) }, right: { ...d.right, points: clean(d.right.points) }, both: clean(d.both) };
        break;
      case "mindmap":
        diagram = { ...d, branches: d.branches.filter((x) => x.label.trim()) };
        break;
      case "cause_effect":
        diagram = { ...d, causes: d.causes.filter((x) => x.label.trim()) };
        break;
      case "ipo":
        diagram = { ...d, inputs: clean(d.inputs), outputs: clean(d.outputs) };
        break;
    }
  }
  return {
    ...slide,
    bullets: clean(slide.bullets),
    notes: { ...slide.notes, questions: slide.notes.questions.filter((q) => q.q.trim() && q.a.trim()) },
    diagram,
  };
}
