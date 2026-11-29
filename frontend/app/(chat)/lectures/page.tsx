"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Loader2, Plus, Presentation, Trash2 } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { LANGUAGES, LectureListItem, STATUS_LABELS } from "@/lib/lectures";
import { useMe } from "@/lib/me";

const STATUS_STYLE: Record<string, string> = {
  ready: "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-400",
  outline_ready: "bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-400",
  drafting: "bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400",
  building: "bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400",
  failed: "bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-400",
};

const STEPS = [
  ["Add your material", "Notes, a book chapter, slides, photos of notes or a recorded lesson."],
  ["Approve the plan", "Change, reorder or remove topics before any slides are made."],
  ["Teach it", "Slides with what to say, a lesson plan, a quiz, homework and a handout."],
];

export default function LecturesPage() {
  const me = useMe();
  const [lectures, setLectures] = useState<LectureListItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const isTeacher = Boolean(me?.is_teacher);

  const load = useCallback(() => {
    api
      .get<LectureListItem[]>("/lectures/", { auth: true })
      .then(setLectures)
      .catch(() => setError("Couldn't load your lectures."));
  }, []);

  useEffect(() => {
    if (isTeacher) load();
  }, [isTeacher, load]);

  async function remove(lecture: LectureListItem) {
    if (!window.confirm(`Delete "${lecture.title}"? This can't be undone.`)) return;
    setDeletingId(lecture.id);
    try {
      await api.delete(`/lectures/${lecture.id}`, { auth: true });
      setLectures((prev) => (prev || []).filter((l) => l.id !== lecture.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't delete this lecture.");
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <main className="flex-1 min-w-0 overflow-y-auto">
      <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8">
        <div className="flex items-start justify-between gap-3 mb-1">
          <h1 className="text-2xl font-semibold tracking-tight text-neutral-900 dark:text-neutral-100">Lecture Studio</h1>
          {isTeacher && (
            <Link
              href="/lectures/new"
              className="shrink-0 flex items-center gap-1.5 text-xs font-medium bg-neutral-900 dark:bg-neutral-100 text-white dark:text-neutral-900 rounded-lg px-3 py-2 hover:bg-neutral-800 dark:hover:bg-white transition-colors"
            >
              <Plus className="h-3.5 w-3.5" />
              New lecture
            </Link>
          )}
        </div>
        <p className="text-sm text-neutral-500 dark:text-neutral-400 mb-6">
          Turn your own notes into a lecture you can teach straight away.
        </p>

        <ol className="grid sm:grid-cols-3 gap-3 mb-8">
          {STEPS.map(([title, text], i) => (
            <li key={title} className="rounded-xl border border-neutral-200 dark:border-neutral-800 p-4">
              <span className="text-[11px] font-semibold text-coral">Step {i + 1}</span>
              <p className="text-sm font-medium text-neutral-900 dark:text-neutral-100 mt-0.5">{title}</p>
              <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">{text}</p>
            </li>
          ))}
        </ol>

        {!me ? (
          <Loader2 className="h-4 w-4 animate-spin text-neutral-400" />
        ) : !isTeacher ? (
          <div className="rounded-2xl border border-neutral-200 dark:border-neutral-800 p-6">
            <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-1">Lecture Studio is for teacher accounts</h2>
            <p className="text-xs text-neutral-500 dark:text-neutral-400">
              Student and teacher accounts are separate. To prepare lectures, sign up for a teacher account with a
              different email address.
            </p>
          </div>
        ) : (
          <>
            {error && <p className="text-xs text-red-600 dark:text-red-400 mb-3">{error}</p>}
            {lectures === null ? (
              <Loader2 className="h-4 w-4 animate-spin text-neutral-400" />
            ) : lectures.length === 0 ? (
              <div className="rounded-xl border border-dashed border-neutral-300 dark:border-neutral-700 px-6 py-10 text-center">
                <Presentation className="h-6 w-6 mx-auto text-neutral-300 dark:text-neutral-600 mb-2" />
                <p className="text-sm text-neutral-500 dark:text-neutral-400">No lectures yet.</p>
                <Link href="/lectures/new" className="text-sm font-medium text-coral hover:underline mt-2 inline-block">
                  Prepare your first lecture
                </Link>
              </div>
            ) : (
              <div className="space-y-2">
                {lectures.map((l) => (
                  <div
                    key={l.id}
                    className="flex items-center gap-3 rounded-xl border border-neutral-200 dark:border-neutral-800 px-4 py-3 hover:bg-neutral-50 dark:hover:bg-neutral-900/60 transition-colors"
                  >
                    <Link href={`/lectures/${l.id}`} className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-neutral-900 dark:text-neutral-100 truncate">{l.title}</p>
                      <p className="text-xs text-neutral-400 dark:text-neutral-500 truncate">
                        {[l.subject, l.level_label, `${l.duration_minutes} min`, LANGUAGES.find((x) => x.value === l.language)?.label,
                          l.slide_count ? `${l.slide_count} slides` : null]
                          .filter(Boolean)
                          .join(" · ")}
                      </p>
                    </Link>
                    <span className={`text-[10px] font-medium px-2 py-0.5 rounded-full shrink-0 ${STATUS_STYLE[l.status]}`}>
                      {STATUS_LABELS[l.status]}
                    </span>
                    <button
                      onClick={() => remove(l)}
                      disabled={deletingId === l.id}
                      aria-label={`Delete ${l.title}`}
                      className="text-neutral-400 hover:text-red-600 dark:hover:text-red-400 p-1 shrink-0"
                    >
                      {deletingId === l.id ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </main>
  );
}
