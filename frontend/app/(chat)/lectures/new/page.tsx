"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Check, Loader2, Upload, X } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { DURATIONS, LANGUAGES, LEVELS, LectureLanguage } from "@/lib/lectures";
import { useChatStore } from "@/lib/chat-store";
import { UPLOAD_ACCEPT, uploadDocument } from "@/lib/upload";

const MAX_TOPICS = 8;
const MAX_DOCS = 10;

export default function NewLecturePage() {
  const router = useRouter();
  const documents = useChatStore((s) => s.documents);
  const documentsLoaded = useChatStore((s) => s.documentsLoaded);
  const loadDocuments = useChatStore((s) => s.loadDocuments);
  const fileInput = useRef<HTMLInputElement>(null);

  const [selected, setSelected] = useState<string[]>([]);
  const [title, setTitle] = useState("");
  const [subject, setSubject] = useState("");
  const [level, setLevel] = useState("secondary");
  const [duration, setDuration] = useState(45);
  const [language, setLanguage] = useState<LectureLanguage>("en");
  const [topics, setTopics] = useState<string[]>([]);
  const [topicInput, setTopicInput] = useState("");
  const [uploading, setUploading] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);

  useEffect(() => {
    loadDocuments().catch(() => {});
  }, [loadDocuments]);

  const isReady = (status: string) => status === "embedded" || status === "ready";
  const processing = (status: string) => !isReady(status) && status !== "failed";

  function toggle(id: string) {
    setSelected((prev) => (prev.includes(id) ? prev.filter((d) => d !== id) : prev.length >= MAX_DOCS ? prev : [...prev, id]));
  }

  async function onFiles(files: FileList | null) {
    if (!files?.length) return;
    setError(null);
    for (const file of Array.from(files)) {
      setUploading((n) => n + 1);
      try {
        const id = await uploadDocument(file);
        setSelected((prev) => (prev.includes(id) ? prev : [...prev, id]));
      } catch (err) {
        setError(err instanceof Error ? err.message : "Upload failed.");
      } finally {
        setUploading((n) => n - 1);
      }
    }
    if (fileInput.current) fileInput.current.value = "";
  }

  function addTopic() {
    const value = topicInput.trim().slice(0, 80);
    if (value && topics.length < MAX_TOPICS && !topics.some((t) => t.toLowerCase() === value.toLowerCase())) {
      setTopics((prev) => [...prev, value]);
    }
    setTopicInput("");
  }

  const chosen = documents.filter((d) => selected.includes(d.id));
  const waiting = chosen.some((d) => processing(d.status));

  async function start() {
    const ready = chosen.filter((d) => isReady(d.status)).map((d) => d.id);
    if (!ready.length) {
      setError("Choose at least one document that has finished processing.");
      return;
    }
    setStarting(true);
    setError(null);
    try {
      const r = await api.post<{ id: string }>(
        "/lectures/",
        {
          document_ids: ready,
          title: title.trim() || undefined,
          subject: subject.trim() || undefined,
          level,
          duration_minutes: duration,
          language,
          topics: topicInput.trim() ? [...topics, topicInput.trim()] : topics,
        },
        { auth: true }
      );
      router.push(`/lectures/${r.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't start the lecture. Please try again.");
      setStarting(false);
    }
  }

  const pill = (active: boolean) =>
    `text-xs px-3 py-1.5 rounded-full border transition-colors ${
      active
        ? "bg-neutral-900 dark:bg-neutral-100 text-white dark:text-neutral-900 border-neutral-900 dark:border-neutral-100"
        : "border-neutral-200 dark:border-neutral-700 text-neutral-600 dark:text-neutral-400 hover:bg-neutral-50 dark:hover:bg-neutral-800"
    }`;
  const label = "block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1.5";
  const input =
    "w-full text-sm rounded-lg border border-neutral-200 dark:border-neutral-700 bg-white dark:bg-neutral-900 px-3 py-2 text-neutral-900 dark:text-neutral-100 placeholder:text-neutral-400 focus:outline-none focus:ring-2 focus:ring-neutral-900/10 dark:focus:ring-neutral-100/10";

  return (
    <main className="flex-1 min-w-0 overflow-y-auto">
      <div className="max-w-2xl mx-auto px-4 sm:px-6 py-8">
        <Link href="/lectures" className="flex items-center gap-1 text-xs text-neutral-400 hover:text-neutral-700 dark:hover:text-neutral-200 mb-6">
          <ArrowLeft className="h-3 w-3" /> Lecture Studio
        </Link>
        <h1 className="text-2xl font-semibold tracking-tight text-neutral-900 dark:text-neutral-100 mb-1">New lecture</h1>
        <p className="text-sm text-neutral-500 dark:text-neutral-400 mb-8">
          The lecture is made only from the material you choose. You&apos;ll see the plan before any slides are made.
        </p>

        <section className="mb-8">
          <div className="flex items-center justify-between gap-3 mb-2">
            <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100">1. Your material</h2>
            <button
              onClick={() => fileInput.current?.click()}
              className="flex items-center gap-1.5 text-xs font-medium border border-neutral-200 dark:border-neutral-700 rounded-lg px-3 py-1.5 hover:bg-neutral-50 dark:hover:bg-neutral-800"
            >
              {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
              Upload new
            </button>
            <input ref={fileInput} type="file" multiple accept={UPLOAD_ACCEPT} className="hidden" onChange={(e) => onFiles(e.target.files)} />
          </div>
          <p className="text-xs text-neutral-500 dark:text-neutral-400 mb-3">
            PDF, Word, PowerPoint, text, photos of notes, audio or video. Pick up to {MAX_DOCS}.
          </p>
          {!documentsLoaded ? (
            <Loader2 className="h-4 w-4 animate-spin text-neutral-400" />
          ) : documents.length === 0 ? (
            <p className="text-sm text-neutral-500 rounded-xl border border-dashed border-neutral-300 dark:border-neutral-700 px-4 py-6 text-center">
              No material yet. Upload your notes to begin.
            </p>
          ) : (
            <div className="max-h-72 overflow-y-auto rounded-xl border border-neutral-200 dark:border-neutral-800 divide-y divide-neutral-100 dark:divide-neutral-800">
              {documents.map((d) => {
                const on = selected.includes(d.id);
                const failed = d.status === "failed";
                return (
                  <button
                    key={d.id}
                    onClick={() => !failed && toggle(d.id)}
                    disabled={failed}
                    aria-pressed={on}
                    className="w-full flex items-center gap-3 px-3 py-2.5 text-left hover:bg-neutral-50 dark:hover:bg-neutral-900 disabled:opacity-50"
                  >
                    <span
                      className={`h-4 w-4 shrink-0 rounded border flex items-center justify-center ${
                        on ? "bg-neutral-900 dark:bg-neutral-100 border-neutral-900 dark:border-neutral-100" : "border-neutral-300 dark:border-neutral-600"
                      }`}
                    >
                      {on && <Check className="h-3 w-3 text-white dark:text-neutral-900" />}
                    </span>
                    <span className="min-w-0 flex-1 truncate text-sm text-neutral-800 dark:text-neutral-200">{d.filename}</span>
                    {processing(d.status) && (
                      <span className="flex items-center gap-1 text-[11px] text-neutral-500">
                        <Loader2 className="h-3 w-3 animate-spin" /> Processing
                      </span>
                    )}
                    {failed && <span className="text-[11px] text-red-600">Couldn&apos;t be read</span>}
                  </button>
                );
              })}
            </div>
          )}
        </section>

        <section className="mb-8 space-y-4">
          <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100">2. About the class</h2>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="lecture-title" className={label}>Lecture title (optional)</label>
              <input id="lecture-title" value={title} onChange={(e) => setTitle(e.target.value)} maxLength={120}
                placeholder="We'll suggest one" className={input} />
            </div>
            <div>
              <label htmlFor="lecture-subject" className={label}>Subject (optional)</label>
              <input id="lecture-subject" value={subject} onChange={(e) => setSubject(e.target.value)} maxLength={80}
                placeholder="e.g. Biology" className={input} />
            </div>
          </div>
          <div>
            <label htmlFor="lecture-level" className={label}>Class level</label>
            <select id="lecture-level" value={level} onChange={(e) => setLevel(e.target.value)} className={input}>
              {LEVELS.map((l) => (
                <option key={l.value} value={l.value}>{l.label}</option>
              ))}
            </select>
          </div>
          <div>
            <span className={label}>Lecture length</span>
            <div className="flex flex-wrap gap-2">
              {DURATIONS.map((m) => (
                <button key={m} onClick={() => setDuration(m)} aria-pressed={duration === m} className={pill(duration === m)}>
                  {m} minutes
                </button>
              ))}
            </div>
          </div>
          <div>
            <span className={label}>Language of the slides</span>
            <div className="flex flex-wrap gap-2">
              {LANGUAGES.map((l) => (
                <button key={l.value} onClick={() => setLanguage(l.value)} aria-pressed={language === l.value} className={pill(language === l.value)}>
                  {l.label}
                </button>
              ))}
            </div>
          </div>
        </section>

        <section className="mb-8">
          <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-1">3. Topics to focus on (optional)</h2>
          <p className="text-xs text-neutral-500 dark:text-neutral-400 mb-3">Leave empty to cover the whole material.</p>
          <div className="flex gap-2">
            <input
              id="lecture-topic"
              value={topicInput}
              onChange={(e) => setTopicInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  addTopic();
                }
              }}
              placeholder="e.g. photosynthesis"
              className={input}
              disabled={topics.length >= MAX_TOPICS}
            />
            <button onClick={addTopic} className="shrink-0 text-xs font-medium border border-neutral-200 dark:border-neutral-700 rounded-lg px-3 hover:bg-neutral-50 dark:hover:bg-neutral-800">
              Add
            </button>
          </div>
          {topics.length > 0 && (
            <div className="flex flex-wrap gap-2 mt-3">
              {topics.map((t) => (
                <span key={t} className="flex items-center gap-1 text-xs bg-neutral-100 dark:bg-neutral-800 rounded-full pl-3 pr-1.5 py-1">
                  {t}
                  <button onClick={() => setTopics((prev) => prev.filter((x) => x !== t))} aria-label={`Remove ${t}`}>
                    <X className="h-3 w-3" />
                  </button>
                </span>
              ))}
            </div>
          )}
        </section>

        {error && <p className="text-xs text-red-600 dark:text-red-400 mb-3">{error}</p>}
        <div className="flex items-center gap-3">
          <button
            onClick={start}
            disabled={starting || !chosen.length || uploading > 0}
            className="flex items-center gap-2 text-sm font-medium bg-coral hover:bg-coral-active text-white rounded-lg px-4 py-2.5 disabled:opacity-50"
          >
            {starting && <Loader2 className="h-4 w-4 animate-spin" />}
            Plan my lecture
          </button>
          <p className="text-xs text-neutral-500">
            {waiting ? "Some material is still processing; only finished files are used." : chosen.length ? `${chosen.length} selected` : "Choose your material first"}
          </p>
        </div>
      </div>
    </main>
  );
}
