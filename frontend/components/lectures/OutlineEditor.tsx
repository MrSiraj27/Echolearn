"use client";

import { useState } from "react";
import { ArrowDown, ArrowUp, Loader2, Plus, Trash2 } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { LectureDetail, OutlineSection, sourceList } from "@/lib/lectures";

const MAX_SECTIONS = 8;
const INTRO_AND_CLOSING = 9;
const QUIZ = 5;

interface Draft {
  title: string;
  objectives: string;
  hook: string;
  sections: (OutlineSection & { pointsText: string })[];
}

function toDraft(lecture: LectureDetail): Draft {
  const o = lecture.outline!;
  return {
    title: o.title || lecture.title,
    objectives: o.objectives.join("\n"),
    hook: o.hook,
    sections: o.sections.map((s) => ({ ...s, pointsText: s.points.join("\n") })),
  };
}

const lines = (text: string) => text.split("\n").map((l) => l.trim()).filter(Boolean);

/** Step 2: the teacher edits, reorders and approves the plan before any slides are written. */
export default function OutlineEditor({
  lecture,
  onChange,
}: {
  lecture: LectureDetail;
  onChange: (detail: LectureDetail) => void;
}) {
  const [draft, setDraft] = useState<Draft>(() => toDraft(lecture));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const teaching = lecture.duration_minutes - INTRO_AND_CLOSING - (lecture.duration_minutes >= 45 ? QUIZ : 0);
  const planned = draft.sections.reduce((n, s) => n + (Number(s.minutes) || 0), 0);

  function update(i: number, patch: Partial<Draft["sections"][number]>) {
    setDraft((d) => ({ ...d, sections: d.sections.map((s, j) => (j === i ? { ...s, ...patch } : s)) }));
  }

  function move(i: number, by: number) {
    setDraft((d) => {
      const sections = [...d.sections];
      const [s] = sections.splice(i, 1);
      sections.splice(i + by, 0, s);
      return { ...d, sections };
    });
  }

  async function build() {
    if (!draft.sections.some((s) => s.title.trim())) {
      setError("Keep at least one topic with a title.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.put(
        `/lectures/${lecture.id}/outline`,
        {
          title: draft.title.trim() || lecture.title,
          objectives: lines(draft.objectives),
          hook: draft.hook.trim(),
          sections: draft.sections
            .filter((s) => s.title.trim())
            .map((s) => ({ id: s.id || null, title: s.title, points: lines(s.pointsText), minutes: Math.max(2, Math.min(60, Number(s.minutes) || 8)) })),
        },
        { auth: true }
      );
      await api.post(`/lectures/${lecture.id}/build`, {}, { auth: true });
      onChange(await api.get<LectureDetail>(`/lectures/${lecture.id}`, { auth: true }));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't start writing the slides. Please try again.");
      setBusy(false);
    }
  }

  async function keepSlides() {
    setBusy(true);
    setError(null);
    try {
      onChange(await api.post<LectureDetail>(`/lectures/${lecture.id}/keep-slides`, {}, { auth: true }));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't go back to your slides.");
      setBusy(false);
    }
  }

  const input =
    "w-full text-sm rounded-lg border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-neutral-900 px-3 py-2 text-neutral-900 dark:text-neutral-100 focus:outline-none focus:ring-2 focus:ring-neutral-900/10";

  return (
    <div className="space-y-6">
      <div className="rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 px-4 py-3 text-sm text-amber-900 dark:text-amber-200">
        Check the plan. Change any topic, reorder or remove topics, or add your own. Slides are written only after you
        press <b>Create slides</b>.
      </div>
      {lecture.error_message && <p className="text-sm text-red-600 dark:text-red-400">{lecture.error_message}</p>}

      <div className="space-y-4">
        <div>
          <label htmlFor="outline-title" className="block text-xs font-medium text-neutral-600 dark:text-neutral-400 mb-1">Lecture title</label>
          <input id="outline-title" value={draft.title} maxLength={120} onChange={(e) => setDraft({ ...draft, title: e.target.value })} dir="auto" className={input} />
        </div>
        <div>
          <label htmlFor="outline-objectives" className="block text-xs font-medium text-neutral-600 dark:text-neutral-400 mb-1">
            Learning objectives (one per line)
          </label>
          <textarea id="outline-objectives" rows={4} value={draft.objectives} onChange={(e) => setDraft({ ...draft, objectives: e.target.value })} dir="auto" className={input} />
        </div>
        <div>
          <label htmlFor="outline-hook" className="block text-xs font-medium text-neutral-600 dark:text-neutral-400 mb-1">Opening question</label>
          <input id="outline-hook" value={draft.hook} maxLength={300} onChange={(e) => setDraft({ ...draft, hook: e.target.value })} dir="auto" className={input} />
        </div>
      </div>

      <div>
        <div className="flex items-baseline justify-between gap-3 mb-2">
          <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100">Topics in teaching order</h2>
          <p className={`text-xs tabular-nums ${Math.abs(planned - teaching) > 5 ? "text-amber-700 dark:text-amber-400" : "text-neutral-500"}`}>
            {planned} of {teaching} teaching minutes
          </p>
        </div>
        <ol className="space-y-3">
          {draft.sections.map((s, i) => (
            <li key={s.id || i} className="rounded-xl border border-neutral-200 dark:border-neutral-800 p-4">
              <div className="flex items-center gap-2">
                <span className="h-6 w-6 shrink-0 rounded-full bg-neutral-900 dark:bg-neutral-100 text-white dark:text-neutral-900 text-xs font-semibold flex items-center justify-center">
                  {i + 1}
                </span>
                <input
                  id={`section-title-${i}`}
                  aria-label={`Topic ${i + 1} title`}
                  value={s.title}
                  maxLength={120}
                  onChange={(e) => update(i, { title: e.target.value })}
                  dir="auto" className={`${input} font-medium`}
                />
                <label className="flex items-center gap-1 text-xs text-neutral-500 shrink-0">
                  <input
                    id={`section-minutes-${i}`}
                    type="number"
                    min={2}
                    max={60}
                    value={s.minutes}
                    onChange={(e) => update(i, { minutes: Number(e.target.value) })}
                    className="w-14 text-sm rounded-lg border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-neutral-900 text-neutral-900 dark:text-neutral-100 px-2 py-1.5 tabular-nums"
                  />
                  min
                </label>
              </div>
              <textarea
                id={`section-points-${i}`}
                aria-label={`Topic ${i + 1} key points`}
                rows={3}
                value={s.pointsText}
                placeholder="Key points to teach, one per line"
                onChange={(e) => update(i, { pointsText: e.target.value })}
                dir="auto" className={`${input} mt-2 text-[13px]`}
              />
              <div className="flex flex-wrap items-center justify-between gap-2 mt-2">
                <p className="text-[11px] text-neutral-500 min-w-0">
                  {s.sources?.length ? `From: ${sourceList(s.sources)}` : "New topic: material is found for it when the slides are written."}
                </p>
                <div className="flex items-center gap-1">
                  <button onClick={() => move(i, -1)} disabled={i === 0} aria-label="Move up" className="p-1.5 rounded hover:bg-neutral-100 dark:hover:bg-neutral-800 disabled:opacity-30">
                    <ArrowUp className="h-3.5 w-3.5" />
                  </button>
                  <button onClick={() => move(i, 1)} disabled={i === draft.sections.length - 1} aria-label="Move down" className="p-1.5 rounded hover:bg-neutral-100 dark:hover:bg-neutral-800 disabled:opacity-30">
                    <ArrowDown className="h-3.5 w-3.5" />
                  </button>
                  <button
                    onClick={() => setDraft((d) => ({ ...d, sections: d.sections.filter((_, j) => j !== i) }))}
                    disabled={draft.sections.length === 1}
                    aria-label="Remove topic"
                    className="p-1.5 rounded text-neutral-500 hover:text-red-600 hover:bg-neutral-100 dark:hover:bg-neutral-800 disabled:opacity-30"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ol>
        {draft.sections.length < MAX_SECTIONS && (
          <button
            onClick={() => setDraft((d) => ({ ...d, sections: [...d.sections, { id: "", title: "", points: [], minutes: 8, pointsText: "" }] }))}
            className="mt-3 flex items-center gap-1.5 text-xs font-medium border border-dashed border-neutral-300 dark:border-neutral-700 rounded-lg px-3 py-2 hover:bg-neutral-50 dark:hover:bg-neutral-900"
          >
            <Plus className="h-3.5 w-3.5" /> Add a topic
          </button>
        )}
      </div>

      {error && <p className="text-sm text-red-600 dark:text-red-400">{error}</p>}
      <div className="flex flex-wrap items-center gap-3">
        <button onClick={build} disabled={busy} className="flex items-center gap-2 text-sm font-medium bg-coral hover:bg-coral-active text-white rounded-lg px-4 py-2.5 disabled:opacity-50">
          {busy && <Loader2 className="h-4 w-4 animate-spin" />}
          {lecture.content ? "Create slides again" : "Create slides"}
        </button>
        {lecture.content && (
          <button
            onClick={keepSlides}
            disabled={busy}
            className="text-sm font-medium border border-neutral-200 dark:border-neutral-700 rounded-lg px-4 py-2.5 hover:bg-neutral-50 dark:hover:bg-neutral-800 disabled:opacity-50"
          >
            Keep my current slides
          </button>
        )}
        <p className="text-xs text-neutral-500">Takes a few minutes. You can leave this page; it keeps going.</p>
      </div>
    </div>
  );
}
