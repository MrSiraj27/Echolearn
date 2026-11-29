"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  Check,
  Copy,
  FileDown,
  ListOrdered,
  Loader2,
  MonitorPlay,
  Network,
  RefreshCw,
  ShieldCheck,
  Trash2,
  Wand2,
} from "lucide-react";
import OutlineEditor from "@/components/lectures/OutlineEditor";
import SlideEditor, { tidySlide } from "@/components/lectures/SlideEditor";
import SlideView from "@/components/lectures/SlideView";
import { api, ApiError } from "@/lib/api";
import {
  DIAGRAM_NAMES,
  KIND_LABELS,
  LANGUAGES,
  LectureDetail,
  Slide,
  downloadLecture,
  needsReview,
  sourceList,
} from "@/lib/lectures";

const POLL_MS = 3000;
type Tab = "slides" | "plan" | "quiz" | "homework" | "handout";

export default function LecturePage() {
  const { lectureId } = useParams<{ lectureId: string }>();
  const [lecture, setLecture] = useState<LectureDetail | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setLecture(await api.get<LectureDetail>(`/lectures/${lectureId}`, { auth: true }));
    } catch (err) {
      if (err instanceof ApiError && (err.status === 404 || err.status === 403)) setNotFound(true);
      else setError("Couldn't load this lecture. Check your connection.");
    }
  }, [lectureId]);

  useEffect(() => {
    let cancelled = false;
    api
      .get<LectureDetail>(`/lectures/${lectureId}`, { auth: true })
      .then((d) => !cancelled && setLecture(d))
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && (err.status === 404 || err.status === 403)) setNotFound(true);
        else setError("Couldn't load this lecture. Check your connection.");
      });
    return () => {
      cancelled = true;
    };
  }, [lectureId]);

  const working = lecture?.status === "drafting" || lecture?.status === "building";
  useEffect(() => {
    if (!working) return;
    const timer = setInterval(() => {
      api
        .get<LectureDetail>(`/lectures/${lectureId}`, { auth: true })
        .then(setLecture)
        .catch(() => {});
    }, POLL_MS);
    return () => clearInterval(timer);
  }, [working, lectureId]);

  async function retry() {
    try {
      await api.post(`/lectures/${lectureId}/retry`, {}, { auth: true });
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't try again.");
    }
  }

  if (notFound) {
    return (
      <main className="flex-1 p-8 text-sm text-neutral-500">
        This lecture wasn&apos;t found. <Link href="/lectures" className="underline">Back to Lecture Studio</Link>
      </main>
    );
  }
  if (!lecture) {
    return (
      <main className="flex-1 p-8">
        {error ? <p className="text-sm text-red-600">{error}</p> : <Loader2 className="h-4 w-4 animate-spin text-neutral-400" />}
      </main>
    );
  }

  const meta = [lecture.subject, lecture.level_label, `${lecture.duration_minutes} min`, LANGUAGES.find((l) => l.value === lecture.language)?.label]
    .filter(Boolean)
    .join(" · ");

  return (
    <main className="flex-1 min-w-0 overflow-y-auto">
      <div className={`${lecture.status === "ready" ? "max-w-6xl" : "max-w-3xl"} mx-auto px-4 sm:px-6 py-8`}>
        <Link href="/lectures" className="flex items-center gap-1 text-xs text-neutral-400 hover:text-neutral-700 dark:hover:text-neutral-200 mb-5">
          <ArrowLeft className="h-3 w-3" /> Lecture Studio
        </Link>
        {lecture.status !== "ready" && (
          <>
            <h1 className="text-2xl font-semibold tracking-tight text-neutral-900 dark:text-neutral-100">{lecture.title}</h1>
            <p className="text-sm text-neutral-500 mb-6">{meta}</p>
          </>
        )}
        {error && <p className="text-sm text-red-600 dark:text-red-400 mb-4">{error}</p>}

        {working && <Progress lecture={lecture} />}
        {lecture.status === "failed" && (
          <div className="rounded-xl border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/30 p-5">
            <p className="text-sm text-red-800 dark:text-red-300 mb-3">{lecture.error_message || "Something went wrong."}</p>
            <button onClick={retry} className="flex items-center gap-1.5 text-sm font-medium bg-neutral-900 dark:bg-neutral-100 text-white dark:text-neutral-900 rounded-lg px-3 py-2">
              <RefreshCw className="h-4 w-4" /> Try again
            </button>
          </div>
        )}
        {lecture.status === "outline_ready" && lecture.outline && <OutlineEditor key={lecture.updated_at} lecture={lecture} onChange={setLecture} />}
        {lecture.status === "ready" && lecture.content && <Workspace key={lecture.id} lecture={lecture} meta={meta} onChange={setLecture} />}
      </div>
    </main>
  );
}

function Progress({ lecture }: { lecture: LectureDetail }) {
  const steps =
    lecture.status === "drafting"
      ? ["Reading your material", "Planning the lecture"]
      : ["Writing the slides and teacher notes", "Writing the summary, quiz and homework", "Checking the slides against your material"];
  return (
    <div className="rounded-2xl border border-neutral-200 dark:border-neutral-800 p-6">
      <div className="flex items-center gap-2 mb-3">
        <Loader2 className="h-4 w-4 animate-spin text-coral" />
        <p className="text-sm font-medium text-neutral-900 dark:text-neutral-100">{lecture.progress_label || "Getting started"}…</p>
      </div>
      <div className="h-2 rounded-full bg-neutral-100 dark:bg-neutral-800 overflow-hidden" role="progressbar" aria-valuenow={lecture.progress} aria-valuemin={0} aria-valuemax={100}>
        <div className="h-full bg-coral transition-all duration-700" style={{ width: `${Math.max(lecture.progress, 3)}%` }} />
      </div>
      <ul className="mt-4 space-y-1 text-xs text-neutral-500">
        {steps.map((s) => (
          <li key={s}>· {s}</li>
        ))}
      </ul>
      <p className="text-xs text-neutral-400 mt-4">
        {lecture.status === "drafting" ? "Usually under a minute." : "Usually 2 to 5 minutes."} You can leave this page; it keeps going.
      </p>
    </div>
  );
}

function Workspace({ lecture, meta, onChange }: { lecture: LectureDetail; meta: string; onChange: (d: LectureDetail) => void }) {
  const router = useRouter();
  const content = lecture.content!;
  const [tab, setTab] = useState<Tab>("slides");
  const [slides, setSlides] = useState<Slide[]>(content.slides);
  const [current, setCurrent] = useState(0);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [animate, setAnimate] = useState(true);
  const listRef = useRef<HTMLOListElement>(null);

  const slide = slides[Math.min(current, slides.length - 1)];
  const reviewCount = slides.filter(needsReview).length;

  function accept(detail: LectureDetail, keepIndex = current) {
    onChange(detail);
    setSlides(detail.content!.slides);
    setCurrent(Math.min(keepIndex, detail.content!.slides.length - 1));
    setDirty(false);
  }

  function edit(next: Slide[], index = current) {
    setSlides(next);
    setCurrent(index);
    setDirty(true);
  }

  async function save(list = slides): Promise<LectureDetail | null> {
    setBusy("save");
    setError(null);
    try {
      const detail = await api.put<LectureDetail>(`/lectures/${lecture.id}/slides`, { slides: list.map(tidySlide) }, { auth: true });
      accept(detail);
      return detail;
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't save your changes.");
      return null;
    } finally {
      setBusy(null);
    }
  }

  async function improve(action: string) {
    if (dirty && !(await save())) return;
    setBusy(action);
    setError(null);
    try {
      accept(await api.post<LectureDetail>(`/lectures/${lecture.id}/slides/${slide.id}/improve`, { action }, { auth: true }));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't change this slide.");
    } finally {
      setBusy(null);
    }
  }

  async function download(kind: "pptx" | "teacher-pack" | "handout") {
    if (dirty && !(await save())) return;
    setBusy(kind);
    setError(null);
    try {
      await downloadLecture(lecture.id, kind, lecture.title, animate);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't download the file.");
    } finally {
      setBusy(null);
    }
  }

  async function refreshQuiz() {
    if (dirty && !(await save())) return;
    setBusy("quiz");
    setError(null);
    try {
      accept(await api.post<LectureDetail>(`/lectures/${lecture.id}/refresh-quiz`, {}, { auth: true }));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't write a new quiz.");
    } finally {
      setBusy(null);
    }
  }

  async function changePlan() {
    if (!window.confirm("Go back to the plan? When you create the slides again, these slides and your edits are replaced.")) return;
    try {
      onChange(await api.post<LectureDetail>(`/lectures/${lecture.id}/back-to-outline`, {}, { auth: true }));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't go back to the plan.");
    }
  }

  async function present() {
    if (dirty && !(await save())) return;
    router.push(`/lectures/${lecture.id}/present?slide=${current + 1}`);
  }

  function move(by: number) {
    const next = [...slides];
    const [s] = next.splice(current, 1);
    next.splice(current + by, 0, s);
    edit(next, current + by);
  }

  const btn =
    "flex items-center gap-1.5 text-xs font-medium border border-neutral-200 dark:border-neutral-700 rounded-lg px-3 py-2 hover:bg-neutral-50 dark:hover:bg-neutral-800 disabled:opacity-50";
  const tabs: [Tab, string][] = [
    ["slides", `Slides (${slides.length})`],
    ["plan", "Lesson plan"],
    ["quiz", `Class quiz (${content.quiz.length})`],
    ["homework", "Homework"],
    ["handout", "Student handout"],
  ];

  return (
    <div>
      <div className="flex flex-wrap items-start justify-between gap-4 mb-4">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-tight text-neutral-900 dark:text-neutral-100">{lecture.title}</h1>
          <p className="text-sm text-neutral-500">{meta}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={present} className="flex items-center gap-1.5 text-xs font-medium bg-coral hover:bg-coral-active text-white rounded-lg px-3 py-2">
            <MonitorPlay className="h-4 w-4" /> Present
          </button>
          <button onClick={() => download("pptx")} disabled={!!busy} className={btn}>
            {busy === "pptx" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileDown className="h-3.5 w-3.5" />} PowerPoint
          </button>
          <label className="flex items-center gap-1.5 text-xs text-neutral-600 dark:text-neutral-400 px-1 cursor-pointer select-none">
            <input
              id="pptx-animate"
              type="checkbox"
              checked={animate}
              onChange={(e) => setAnimate(e.target.checked)}
              className="accent-neutral-900 dark:accent-neutral-100"
            />
            Click-by-click animations
          </label>
          <button onClick={() => download("teacher-pack")} disabled={!!busy} className={btn}>
            {busy === "teacher-pack" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileDown className="h-3.5 w-3.5" />} Teacher pack
          </button>
          <button onClick={() => download("handout")} disabled={!!busy} className={btn}>
            {busy === "handout" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileDown className="h-3.5 w-3.5" />} Student handout
          </button>
          <button onClick={changePlan} disabled={!!busy} className={btn}>
            <ListOrdered className="h-3.5 w-3.5" /> Change plan
          </button>
        </div>
      </div>

      {reviewCount > 0 ? (
        <div className="flex items-start gap-2 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 px-4 py-3 mb-4 text-sm text-amber-900 dark:text-amber-200">
          <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" />
          <p>
            {reviewCount} slide{reviewCount > 1 ? "s" : ""} may say something that isn&apos;t in your material. They&apos;re marked
            in the list. Check them before class.
          </p>
        </div>
      ) : (
        <div className="flex items-center gap-2 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900 px-4 py-2.5 mb-4 text-sm text-emerald-900 dark:text-emerald-200">
          <ShieldCheck className="h-4 w-4 shrink-0" /> Every slide matches your material. AI can still be wrong, so read the slides before class.
        </div>
      )}
      {content.warnings?.map((w) => (
        <p key={w} className="text-xs text-amber-700 dark:text-amber-400 mb-2">{w}</p>
      ))}
      {error && <p className="text-sm text-red-600 dark:text-red-400 mb-3">{error}</p>}

      <div role="tablist" className="flex gap-1 border-b border-neutral-200 dark:border-neutral-800 mb-5 overflow-x-auto overflow-y-hidden">
        {tabs.map(([value, text]) => (
          <button
            key={value}
            role="tab"
            aria-selected={tab === value}
            onClick={() => setTab(value)}
            className={`shrink-0 text-sm px-3 py-2 -mb-px border-b-2 transition-colors ${
              tab === value ? "border-coral text-neutral-900 dark:text-neutral-100 font-medium" : "border-transparent text-neutral-500 hover:text-neutral-800 dark:hover:text-neutral-200"
            }`}
          >
            {text}
          </button>
        ))}
      </div>

      {tab === "slides" && slide && (
        <div className="grid lg:grid-cols-[240px_minmax(0,1fr)] gap-5">
          <ol ref={listRef} className="flex lg:flex-col gap-1.5 overflow-x-auto lg:overflow-visible lg:max-h-[75vh] lg:overflow-y-auto pb-2 lg:pb-0 lg:pr-1">
            {slides.map((s, i) => (
              <li key={s.id} className="shrink-0 w-44 lg:w-auto">
                <button
                  onClick={() => setCurrent(i)}
                  aria-current={i === current}
                  className={`w-full flex items-start gap-2 rounded-lg px-2.5 py-2 text-left transition-colors ${
                    i === current ? "bg-neutral-900 dark:bg-neutral-100 text-white dark:text-neutral-900" : "hover:bg-neutral-100 dark:hover:bg-neutral-900"
                  }`}
                >
                  <span className="text-[11px] tabular-nums opacity-60 w-5 shrink-0 pt-px">{i + 1}</span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-[13px] leading-snug truncate">{s.title || KIND_LABELS[s.kind]}</span>
                    <span className="block text-[10.5px] opacity-60">
                      {s.kind === "diagram" && s.diagram ? DIAGRAM_NAMES[s.diagram.type] : KIND_LABELS[s.kind]} · {s.notes.minutes} min
                    </span>
                  </span>
                  {needsReview(s) && <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-500 mt-0.5" aria-label="Check this slide" />}
                </button>
              </li>
            ))}
          </ol>

          <div className="min-w-0 space-y-4">
            <div className="rounded-xl border border-neutral-200 dark:border-neutral-800 p-2 bg-neutral-100 dark:bg-neutral-900">
              <SlideView slide={slide} number={current + 1} lectureTitle={lecture.title} language={lecture.language} />
            </div>

            {needsReview(slide) && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 px-4 py-3">
                <p className="text-sm text-amber-900 dark:text-amber-200 min-w-0">
                  <b>Check this slide.</b> {slide.check_result?.reason}
                </p>
                <button
                  onClick={() => edit(slides.map((s, i) => (i === current ? { ...s, check_result: { status: "review", dismissed: true } } : s)))}
                  className="flex items-center gap-1 text-xs font-medium rounded-lg bg-white dark:bg-neutral-900 border border-amber-300 dark:border-amber-800 px-2.5 py-1.5"
                >
                  <Check className="h-3.5 w-3.5" /> I checked it
                </button>
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2">
              {slide.kind !== "title" && (
                <>
                  {[
                    ["simpler", "Make easier"],
                    ["example", "Add example"],
                    ["shorter", "Shorten"],
                    ["regenerate", "Rewrite"],
                  ].map(([action, text]) => (
                    <button key={action} onClick={() => improve(action)} disabled={!!busy} className={btn}>
                      {busy === action ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Wand2 className="h-3.5 w-3.5" />} {text}
                    </button>
                  ))}
                  {!["check", "hook", "homework", "diagram"].includes(slide.kind) && (
                    <button onClick={() => improve("diagram")} disabled={!!busy} className={btn}>
                      {busy === "diagram" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Network className="h-3.5 w-3.5" />} Turn into diagram
                    </button>
                  )}
                  <span className="w-px h-6 bg-neutral-200 dark:bg-neutral-800 mx-1" />
                </>
              )}
              <button onClick={() => move(-1)} disabled={current === 0} aria-label="Move slide up" className={btn}>
                <ArrowUp className="h-3.5 w-3.5" />
              </button>
              <button onClick={() => move(1)} disabled={current === slides.length - 1} aria-label="Move slide down" className={btn}>
                <ArrowDown className="h-3.5 w-3.5" />
              </button>
              <button
                onClick={() => {
                  const copy = { ...structuredClone(slide), id: Math.random().toString(16).slice(2, 10) };
                  edit([...slides.slice(0, current + 1), copy, ...slides.slice(current + 1)], current + 1);
                }}
                className={btn}
              >
                <Copy className="h-3.5 w-3.5" /> Duplicate
              </button>
              <button
                onClick={() => slides.length > 1 && edit(slides.filter((_, i) => i !== current), Math.max(0, current - 1))}
                disabled={slides.length === 1}
                className={`${btn} hover:text-red-600`}
              >
                <Trash2 className="h-3.5 w-3.5" /> Delete
              </button>
            </div>

            <SlideEditor key={slide.id} slide={slide} onChange={(s) => edit(slides.map((x, i) => (i === current ? s : x)))} />

            {slide.sources && slide.sources.length > 0 && (
              <p className="text-xs text-neutral-500">
                <b className="font-medium">From your material:</b> {sourceList(slide.sources)}
              </p>
            )}
          </div>
        </div>
      )}

      {tab === "plan" && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="text-left text-xs text-neutral-500 border-b border-neutral-200 dark:border-neutral-800">
                <th className="py-2 pr-4 font-medium">Time</th>
                <th className="py-2 pr-4 font-medium">Activity</th>
                <th className="py-2 pr-4 font-medium">Slides</th>
                <th className="py-2 font-medium">Students</th>
              </tr>
            </thead>
            <tbody>
              {content.lesson_plan.map((row, i) => (
                <tr key={i} className="border-b border-neutral-100 dark:border-neutral-900 align-top">
                  <td className="py-2.5 pr-4 whitespace-nowrap tabular-nums text-neutral-600 dark:text-neutral-400">
                    {row.start} – {row.end}
                  </td>
                  <td className="py-2.5 pr-4 font-medium text-neutral-900 dark:text-neutral-100">{row.activity}</td>
                  <td className="py-2.5 pr-4 tabular-nums text-neutral-500">{row.slides.length ? `${row.slides[0]}–${row.slides[row.slides.length - 1]}` : "–"}</td>
                  <td className="py-2.5 text-neutral-600 dark:text-neutral-400">{row.students}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="text-xs text-neutral-400 mt-3">Times come from the minutes on each slide. Change them in the slide&apos;s teacher notes.</p>
        </div>
      )}

      {tab === "quiz" && (
        <div className="space-y-4 max-w-3xl">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm text-neutral-500">For the end of the lesson. Answers are in the teacher pack; the student handout has the questions only.</p>
            <button onClick={refreshQuiz} disabled={!!busy} className={btn}>
              {busy === "quiz" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />} Write new quiz and homework
            </button>
          </div>
          <ol className="space-y-3">
            {content.quiz.map((q, i) => (
              <li key={i} className="rounded-xl border border-neutral-200 dark:border-neutral-800 p-4">
                <p className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                  {i + 1}. {q.question}
                </p>
                <ul className="mt-2 space-y-1">
                  {q.options.map((o, j) => (
                    <li key={j} className={`text-sm ${j === q.answer_index ? "text-emerald-700 dark:text-emerald-400 font-medium" : "text-neutral-600 dark:text-neutral-400"}`}>
                      {"ABCDE"[j]}. {o} {j === q.answer_index && "✓"}
                    </li>
                  ))}
                </ul>
                {q.explanation && <p className="text-xs text-neutral-500 mt-2">{q.explanation}</p>}
              </li>
            ))}
          </ol>
        </div>
      )}

      {tab === "homework" && (
        <ol className="space-y-3 max-w-3xl">
          {content.homework.length === 0 && <p className="text-sm text-neutral-500">No homework was written. Use “Write new quiz and homework” on the Class quiz tab.</p>}
          {content.homework.map((h, i) => (
            <li key={i} className="rounded-xl border border-neutral-200 dark:border-neutral-800 p-4">
              <p className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                {i + 1}. {h.task} <span className="text-neutral-500 font-normal">({h.marks} marks)</span>
              </p>
              {h.guide && (
                <p className="text-sm text-neutral-600 dark:text-neutral-400 mt-2">
                  <b className="font-medium">Marking guide:</b> {h.guide}
                </p>
              )}
            </li>
          ))}
        </ol>
      )}

      {tab === "handout" && (
        <div className="max-w-3xl rounded-xl border border-neutral-200 dark:border-neutral-800 p-6 space-y-5" dir={lecture.language === "ur" ? "rtl" : "ltr"}>
          <h2 className="text-xl font-semibold text-neutral-900 dark:text-neutral-100">{content.handout.title}</h2>
          {content.handout.objectives.length > 0 && (
            <section>
              <h3 className="text-sm font-semibold mb-1.5">In this lesson you will learn to</h3>
              <ul className="list-disc ps-5 text-sm space-y-1 text-neutral-700 dark:text-neutral-300">
                {content.handout.objectives.map((o) => <li key={o}>{o}</li>)}
              </ul>
            </section>
          )}
          {content.handout.sections.map((s) => (
            <section key={s.title}>
              <h3 className="text-sm font-semibold mb-1.5">{s.title}</h3>
              <ul className="list-disc ps-5 text-sm space-y-1 text-neutral-700 dark:text-neutral-300">
                {s.points.map((p) => <li key={p}>{p}</li>)}
              </ul>
            </section>
          ))}
          {content.handout.terms.length > 0 && (
            <section>
              <h3 className="text-sm font-semibold mb-1.5">Key terms</h3>
              <dl className="text-sm grid sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] gap-x-4 gap-y-1.5">
                {content.handout.terms.map((t) => (
                  <div key={t.term} className="contents">
                    <dt className="font-medium text-neutral-900 dark:text-neutral-100">{t.term}</dt>
                    <dd className="text-neutral-600 dark:text-neutral-400">{t.meaning}</dd>
                  </div>
                ))}
              </dl>
            </section>
          )}
          {content.handout.takeaways.length > 0 && (
            <section>
              <h3 className="text-sm font-semibold mb-1.5">Summary</h3>
              <ul className="list-disc ps-5 text-sm space-y-1 text-neutral-700 dark:text-neutral-300">
                {content.handout.takeaways.map((t) => <li key={t}>{t}</li>)}
              </ul>
            </section>
          )}
          <p className="text-xs text-neutral-400" dir="ltr">The Word download also includes the quiz questions (without answers) and the homework.</p>
        </div>
      )}

      {dirty && (
        <div className="sticky bottom-4 mt-6 flex items-center justify-between gap-3 rounded-xl border border-neutral-200 dark:border-neutral-800 bg-white dark:bg-neutral-950 shadow-lg px-4 py-3">
          <p className="text-sm text-neutral-700 dark:text-neutral-300">You have unsaved changes.</p>
          <div className="flex gap-2">
            <button
              onClick={() => {
                setSlides(content.slides);
                setCurrent((c) => Math.min(c, content.slides.length - 1));
                setDirty(false);
              }}
              className={btn}
            >
              Discard
            </button>
            <button
              onClick={() => save()}
              disabled={busy === "save"}
              className="flex items-center gap-1.5 text-xs font-medium bg-neutral-900 dark:bg-neutral-100 text-white dark:text-neutral-900 rounded-lg px-3 py-2"
            >
              {busy === "save" && <Loader2 className="h-3.5 w-3.5 animate-spin" />} Save changes
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
