"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ChevronLeft, ChevronRight, Eye, Layers, Loader2, Maximize, Pause, Play, StickyNote, X } from "lucide-react";
import SlideView from "@/components/lectures/SlideView";
import { api } from "@/lib/api";
import { LectureDetail, optionLetter, revealSteps, sourceList } from "@/lib/lectures";

const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

/** Presenter mode: the slide large, the teacher's notes beside it, and a lesson timer. */
export default function PresentPage() {
  const { lectureId } = useParams<{ lectureId: string }>();
  const router = useRouter();
  const root = useRef<HTMLDivElement>(null);
  const [lecture, setLecture] = useState<LectureDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  // Where the teacher is: the slide, and how many of its parts have been revealed.
  const [pos, setPos] = useState({ index: 0, step: 0 });
  const [startIndex, setStartIndex] = useState(0);
  const [showNotes, setShowNotes] = useState(true);
  const [stepByStep, setStepByStep] = useState(true);
  const [elapsed, setElapsed] = useState(0);
  const [running, setRunning] = useState(true);

  useEffect(() => {
    api
      .get<LectureDetail>(`/lectures/${lectureId}`, { auth: true })
      .then((d) => {
        if (!d.content) {
          setError("This lecture isn't ready yet.");
          return;
        }
        const start = Number(new URLSearchParams(window.location.search).get("slide")) || 1;
        const first = Math.min(Math.max(start - 1, 0), d.content.slides.length - 1);
        setPos({ index: first, step: 0 });
        setStartIndex(first);
        setLecture(d);
      })
      .catch(() => setError("Couldn't load this lecture."));
  }, [lectureId]);

  useEffect(() => {
    if (!running) return;
    const t = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [running]);

  const slideList = lecture?.content?.slides;
  /** → reveals the next part of the slide, then moves on; ← takes parts away, then goes back. */
  const go = useCallback(
    (by: number) => {
      if (!slideList) return;
      setPos(({ index, step }) => {
        const total = stepByStep ? revealSteps(slideList[index]) : 0;
        if (by > 0) {
          if (step < total) return { index, step: step + 1 };
          return index < slideList.length - 1 ? { index: index + 1, step: 0 } : { index, step };
        }
        if (step > 0) return { index, step: step - 1 };
        if (index === 0) return { index, step };
        return { index: index - 1, step: stepByStep ? revealSteps(slideList[index - 1]) : 0 };
      });
    },
    [slideList, stepByStep]
  );
  const jump = useCallback(
    (by: number) => setPos(({ index }) => ({ index: Math.min(Math.max(index + by, 0), (slideList?.length || 1) - 1), step: 0 })),
    [slideList]
  );
  const revealAll = useCallback(
    () => slideList && setPos(({ index, step }) => ({ index, step: step >= revealSteps(slideList[index]) ? 0 : revealSteps(slideList[index]) })),
    [slideList]
  );

  const exit = useCallback(() => {
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    router.push(`/lectures/${lectureId}`);
  }, [router, lectureId]);

  const fullscreen = useCallback(() => {
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    else root.current?.requestFullscreen?.().catch(() => {});
  }, []);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (["ArrowRight", "PageDown", " ", "Enter"].includes(e.key)) {
        e.preventDefault();
        go(1);
      } else if (["ArrowLeft", "PageUp", "Backspace"].includes(e.key)) {
        e.preventDefault();
        go(-1);
      } else if (e.key.toLowerCase() === "n") setShowNotes((v) => !v);
      else if (e.key.toLowerCase() === "a") revealAll();
      else if (e.key.toLowerCase() === "f") fullscreen();
      else if (e.key === "Escape" && !document.fullscreenElement) exit();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [go, revealAll, fullscreen, exit]);

  if (!lecture?.content) {
    return (
      <div className="fixed inset-0 z-50 bg-neutral-950 text-neutral-300 flex items-center justify-center text-sm">
        {error ? (
          <p>
            {error}{" "}
            <button onClick={exit} className="underline">Go back</button>
          </p>
        ) : (
          <Loader2 className="h-5 w-5 animate-spin" />
        )}
      </div>
    );
  }

  const slides = lecture.content.slides;
  const { index, step } = pos;
  const slide = slides[index];
  const total = stepByStep ? revealSteps(slide) : 0;
  const plannedBefore = slides.slice(0, index).reduce((n, s) => n + s.notes.minutes, 0);
  const plannedTotal = slides.reduce((n, s) => n + s.notes.minutes, 0);
  // Pace is measured from the slide the teacher started presenting at.
  const plannedFromStart = plannedBefore - slides.slice(0, startIndex).reduce((n, s) => n + s.notes.minutes, 0);
  const behind = Math.round(elapsed / 60 - plannedFromStart);
  const pace = behind > 2 ? `${behind} min behind plan` : behind < -2 ? `${-behind} min ahead of plan` : "On time";
  const bar = "flex items-center gap-1.5 text-xs rounded-lg px-2.5 py-1.5 hover:bg-white/10 disabled:opacity-40";

  return (
    <div ref={root} className="fixed inset-0 z-50 bg-neutral-950 text-neutral-100 flex flex-col">
      <header className="shrink-0 flex flex-wrap items-center gap-2 px-4 py-2 border-b border-white/10">
        <p className="min-w-0 flex-1 truncate text-sm font-medium">{lecture.title}</p>
        <span className="text-xs tabular-nums text-neutral-400">
          Slide {index + 1} / {slides.length}
          {total > 0 && ` · part ${step} of ${total}`}
        </span>
        <span className="text-xs tabular-nums px-2 py-1 rounded bg-white/5" title={`Planned: ${plannedTotal} min`}>
          {clock(elapsed)} · <span className={behind > 2 ? "text-amber-400" : "text-neutral-400"}>{pace}</span>
        </span>
        <button onClick={() => setRunning((r) => !r)} className={bar} aria-label={running ? "Pause timer" : "Start timer"}>
          {running ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
        </button>
        {total > 0 && (
          <button onClick={revealAll} className={bar} aria-pressed={step >= total}>
            <Eye className="h-3.5 w-3.5" /> {step >= total ? "Hide all" : slide.check ? "Show answer" : "Show all"}
          </button>
        )}
        <button
          onClick={() => {
            setStepByStep((v) => !v);
            setPos(({ index }) => ({ index, step: 0 }));
          }}
          className={bar}
          aria-pressed={stepByStep}
          title="Reveal each slide part by part"
        >
          <Layers className="h-3.5 w-3.5" /> Step by step: {stepByStep ? "on" : "off"}
        </button>
        <button onClick={() => setShowNotes((v) => !v)} className={bar} aria-pressed={showNotes}>
          <StickyNote className="h-3.5 w-3.5" /> Notes
        </button>
        <button onClick={fullscreen} className={bar}>
          <Maximize className="h-3.5 w-3.5" /> Full screen
        </button>
        <button onClick={exit} className={bar}>
          <X className="h-3.5 w-3.5" /> Exit
        </button>
      </header>

      <div className={`flex-1 min-h-0 flex ${showNotes ? "flex-col lg:flex-row" : ""}`}>
        <div className="flex-1 min-w-0 min-h-0 flex items-center justify-center p-4 relative">
          <div
            className={
              showNotes
                ? "w-[min(100%,calc((100dvh_-_300px)_*_1.7778))] lg:w-[min(100%,calc((100dvh_-_110px)_*_1.7778))]"
                : "w-[min(100%,calc((100dvh_-_110px)_*_1.7778))]"
            }
          >
            <SlideView
              slide={slide}
              number={index + 1}
              lectureTitle={lecture.title}
              language={lecture.language}
              step={stepByStep ? step : slide.check ? 0 : undefined}
            />
          </div>
          <button onClick={() => jump(-1)} disabled={index === 0} aria-label="Previous slide" className="absolute left-2 top-1/2 -translate-y-1/2 p-2 rounded-full bg-white/5 hover:bg-white/15 disabled:opacity-20">
            <ChevronLeft className="h-5 w-5" />
          </button>
          <button onClick={() => jump(1)} disabled={index === slides.length - 1} aria-label="Next slide" className="absolute right-2 top-1/2 -translate-y-1/2 p-2 rounded-full bg-white/5 hover:bg-white/15 disabled:opacity-20">
            <ChevronRight className="h-5 w-5" />
          </button>
        </div>

        {showNotes && (
          <aside className="shrink-0 h-[190px] lg:h-auto lg:w-[380px] overflow-y-auto border-t lg:border-t-0 lg:border-l border-white/10 p-5 space-y-4 text-sm" dir={lecture.language === "ur" ? "rtl" : "ltr"}>
            <p className="text-xs text-neutral-400" dir="ltr">
              Plan: {slide.notes.minutes} min on this slide · {plannedBefore} min used before it
            </p>
            {slide.notes.say ? <p className="leading-relaxed text-neutral-100 whitespace-pre-line">{slide.notes.say}</p> : <p className="text-neutral-500">No notes for this slide.</p>}
            {slide.example && (
              <p className="text-neutral-300">
                <b className="text-neutral-100">Example:</b> {slide.example}
              </p>
            )}
            {slide.check && (
              <p className="text-emerald-300">
                <b>Answer:</b> {optionLetter(slide.check.answer_index, lecture.language)} {slide.check.options[slide.check.answer_index]}
                {slide.check.explanation ? ` · ${slide.check.explanation}` : ""}
              </p>
            )}
            {slide.notes.questions.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-semibold text-neutral-400">Students may ask</p>
                {slide.notes.questions.map((q, i) => (
                  <div key={i}>
                    <p className="text-neutral-100">{q.q}</p>
                    <p className="text-neutral-400">→ {q.a}</p>
                  </div>
                ))}
              </div>
            )}
            {slide.sources && slide.sources.length > 0 && (
              <p className="text-xs text-neutral-500">From: {sourceList(slide.sources)}</p>
            )}
            <p className="text-[11px] text-neutral-600" dir="ltr">Keys: → next part · ← back · A show all · N notes · F full screen. The side arrows jump a whole slide.</p>
          </aside>
        )}
      </div>
    </div>
  );
}
