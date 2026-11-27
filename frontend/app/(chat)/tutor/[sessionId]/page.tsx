"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import ReactMarkdown from "react-markdown";
import { normalizeMath, rehypePlugins, remarkPlugins } from "@/lib/markdown";
import { AnimatePresence } from "framer-motion";
import { ArrowLeft, BookOpen, GraduationCap, Loader2, Send } from "lucide-react";
import SourceViewer from "@/components/SourceViewer";
import { TranslationBody } from "@/components/LanguageExplain";
import { api, ApiError, authFetch } from "@/lib/api";
import { Citation, TutorSession, TutorSourceRef, TutorTurn } from "@/lib/types";

const PROSE =
  "prose prose-sm dark:prose-invert prose-neutral max-w-none break-words text-neutral-800 dark:text-neutral-200 leading-relaxed [&_.katex-display]:overflow-x-auto";

function TutorText({ text, language }: { text: string; language: string }) {
  if (language === "ur" || language === "roman_ur") {
    return <TranslationBody text={text} language={language} />;
  }
  return (
    <div className={PROSE}>
      <ReactMarkdown remarkPlugins={remarkPlugins} rehypePlugins={rehypePlugins}>
        {normalizeMath(text)}
      </ReactMarkdown>
    </div>
  );
}

function formatTime(seconds: number): string {
  const total = Math.floor(seconds);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = String(total % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${s}` : `${m}:${s}`;
}

function refLabel(r: TutorSourceRef): string {
  const name = (r.filename ?? "Source").replace(/\.[^.]+$/, "");
  const short = name.length > 28 ? `${name.slice(0, 26)}…` : name;
  if (r.page_number != null) return `${short} · p.${r.page_number}`;
  if (r.start_time_seconds != null) return `${short} · ${formatTime(r.start_time_seconds)}`;
  return short;
}

function SourceChips({ refs, onOpen }: { refs: TutorSourceRef[] | null; onOpen: (c: Citation) => void }) {
  if (!refs || refs.length === 0) return null;
  // One chip per distinct place (a recording gives several timestamps of the same file).
  const unique = refs.filter((r, i) => refs.findIndex((o) => refLabel(o) === refLabel(r)) === i);
  return (
    <div className="mt-2 flex flex-wrap gap-1.5">
      {unique.slice(0, 4).map((r, i) => {
        const label = refLabel(r);
        return r.document_id && r.page_number != null ? (
          <button
            key={i}
            onClick={() => onOpen({ filename: r.filename, page_number: r.page_number, document_id: r.document_id })}
            className="inline-flex items-center gap-1 rounded-full border border-neutral-200 px-2 py-0.5 text-[11px] text-neutral-500 transition-colors hover:bg-neutral-100 dark:border-neutral-700 dark:text-neutral-400 dark:hover:bg-neutral-800"
            title="Open the page this is based on"
          >
            <BookOpen className="h-3 w-3" />
            {label}
          </button>
        ) : (
          <span
            key={i}
            className="inline-flex items-center gap-1 rounded-full border border-neutral-200 px-2 py-0.5 text-[11px] text-neutral-500 dark:border-neutral-700 dark:text-neutral-400"
          >
            <BookOpen className="h-3 w-3" />
            {label}
          </span>
        );
      })}
    </div>
  );
}

type StreamResult = { text: string; done: Record<string, unknown> | null; error: string | null };

/** Read a server-sent-events reply: token pieces, then `done` (or `error`). */
async function readStream(res: Response, onText: (text: string) => void): Promise<StreamResult> {
  const reader = res.body!.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let text = "";
  let done: Record<string, unknown> | null = null;
  let error: string | null = null;
  for (;;) {
    const { done: finished, value } = await reader.read();
    if (finished) break;
    buffer += decoder.decode(value, { stream: true });
    const blocks = buffer.split("\n\n");
    buffer = blocks.pop() || "";
    for (const block of blocks) {
      let event = "message";
      let data = "";
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        if (line.startsWith("data:")) data = line.slice(5).trim();
      }
      if (!data) continue;
      const parsed = JSON.parse(data);
      if (event === "token") {
        text += parsed.content;
        onText(text);
      } else if (event === "done") done = parsed;
      else if (event === "error") error = parsed.detail;
    }
  }
  return { text, done, error };
}

export default function TutorSessionPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const router = useRouter();
  const [session, setSession] = useState<TutorSession | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [input, setInput] = useState("");
  const [draft, setDraft] = useState<string | null>(null); // tutor reply being streamed
  const [pendingStudent, setPendingStudent] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [viewing, setViewing] = useState<Citation | null>(null);
  const startedRef = useRef(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  const refresh = useCallback(async () => {
    const data = await api.get<TutorSession>(`/tutor/sessions/${sessionId}`, { auth: true });
    setSession(data);
    return data;
  }, [sessionId]);

  /** Stream the tutor's opening explanation of the topic (only once per session). */
  const startExplanation = useCallback(async () => {
    setBusy(true);
    setError(null);
    setDraft("");
    try {
      const res = await authFetch(`/tutor/sessions/${sessionId}/start`, { method: "POST" });
      if (!res.ok || !res.body) {
        const detail = await res.json().then((d) => d.detail).catch(() => null);
        throw new Error(detail || "The tutor couldn't start just now.");
      }
      const result = await readStream(res, setDraft);
      if (result.error) setError(result.error);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "The tutor couldn't start just now.");
    } finally {
      setDraft(null);
      setBusy(false);
    }
  }, [sessionId, refresh]);

  useEffect(() => {
    let cancelled = false;
    api
      .get<TutorSession>(`/tutor/sessions/${sessionId}`, { auth: true })
      .then((data) => {
        if (cancelled) return;
        setSession(data);
        // A new session has no messages yet: the tutor opens by explaining the topic.
        if (data.mode === "chat" && data.status === "active" && data.turns.length === 0 && !startedRef.current) {
          startedRef.current = true;
          void startExplanation();
        }
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 404) setNotFound(true);
        else setError("Couldn't load this session.");
      });
    return () => {
      cancelled = true;
    };
  }, [sessionId, startExplanation]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [session?.turns.length, draft, pendingStudent]);

  async function ask() {
    const content = input.trim();
    if (!content || busy || !session || session.status !== "active") return;
    setBusy(true);
    setError(null);
    setInput("");
    setPendingStudent(content);
    setDraft("");
    try {
      const res = await authFetch(`/tutor/sessions/${sessionId}/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content }),
      });
      if (!res.ok || !res.body) {
        const detail = await res.json().then((d) => d.detail).catch(() => null);
        throw new Error(detail || "The tutor couldn't answer just now.");
      }
      const result = await readStream(res, setDraft);
      if (result.done?.retry) {
        setInput(content); // nothing was saved or charged: give the question back
        setError(result.text || "The tutor couldn't answer just now. Please try again.");
      }
      await refresh();
    } catch (err) {
      setInput(content);
      setError(err instanceof Error ? err.message : "The tutor couldn't answer just now.");
    } finally {
      setDraft(null);
      setPendingStudent(null);
      setBusy(false);
    }
  }

  if (notFound) {
    return (
      <main className="flex-1 px-6 py-10">
        <p className="text-sm text-neutral-500">This session doesn&apos;t exist (or was deleted).</p>
      </main>
    );
  }
  if (!session) {
    return (
      <main className="flex-1 px-6 py-10">
        {error ? <p className="text-sm text-red-600">{error}</p> : <Loader2 className="h-4 w-4 animate-spin text-neutral-400" />}
      </main>
    );
  }

  const isChat = session.mode === "chat";
  // Every chat stays open: it can be continued any time, even after a long break.
  const canAsk = isChat;
  const waitingForExplanation = isChat && session.turns.length === 0;

  return (
    <>
      <main className="flex min-h-0 min-w-0 flex-1 flex-col">
        <div className="border-b border-neutral-200 px-4 pt-4 pb-3 sm:px-6 dark:border-neutral-800">
          <div className="mx-auto flex max-w-2xl items-center justify-between gap-3">
            <button
              onClick={() => router.push("/tutor")}
              className="flex items-center gap-1 text-xs text-neutral-400 hover:text-neutral-700 dark:hover:text-neutral-200"
            >
              <ArrowLeft className="h-3 w-3" />
              Tutor
            </button>
            <p className="flex min-w-0 items-center gap-1.5 truncate text-sm font-medium text-neutral-800 dark:text-neutral-200">
              <GraduationCap className="h-4 w-4 shrink-0 text-coral" />
              <span className="truncate">{session.topic}</span>
            </p>
            <span className="w-16" />
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-4 py-5 sm:px-6">
          <div className="mx-auto max-w-2xl space-y-4">
            {!isChat && (
              <p className="rounded-xl bg-neutral-50 px-4 py-3 text-xs text-neutral-500 dark:bg-neutral-900/60 dark:text-neutral-400">
                This is an older tutor session from the question-and-hint format, shown read-only.{" "}
                <Link href="/tutor" className="underline">
                  Start a new session
                </Link>{" "}
                to have a topic explained and ask questions.
              </p>
            )}

            {session.turns.map((turn: TutorTurn) =>
              turn.role === "student" ? (
                <div key={turn.id} className="flex justify-end">
                  <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-neutral-900 px-4 py-2.5 text-sm text-white dark:bg-neutral-100 dark:text-neutral-900">
                    {turn.content}
                  </div>
                </div>
              ) : (
                <div key={turn.id} className="flex justify-start">
                  <div className="max-w-[94%] rounded-2xl rounded-bl-sm bg-neutral-50 px-4 py-3 dark:bg-neutral-900/60">
                    <TutorText text={turn.content} language={session.language} />
                    {turn.turn_type !== "summary" && <SourceChips refs={turn.source_refs} onOpen={setViewing} />}
                  </div>
                </div>
              )
            )}

            {pendingStudent && (
              <div className="flex justify-end">
                <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-neutral-900 px-4 py-2.5 text-sm text-white dark:bg-neutral-100 dark:text-neutral-900">
                  {pendingStudent}
                </div>
              </div>
            )}
            {draft !== null && (
              <div className="flex justify-start">
                <div className="max-w-[94%] rounded-2xl rounded-bl-sm bg-neutral-50 px-4 py-3 dark:bg-neutral-900/60">
                  {draft ? (
                    <TutorText text={draft} language={session.language} />
                  ) : (
                    <span className="inline-flex items-center gap-1.5 text-xs text-neutral-400">
                      <Loader2 className="h-3 w-3 animate-spin" />
                      {waitingForExplanation ? "Reading your documents and preparing a simple explanation…" : "Thinking…"}
                    </span>
                  )}
                </div>
              </div>
            )}

            {waitingForExplanation && !busy && error && (
              <button
                onClick={() => void startExplanation()}
                className="rounded-lg border border-neutral-300 px-3 py-2 text-xs font-medium text-neutral-700 dark:border-neutral-700 dark:text-neutral-300"
              >
                Try the explanation again
              </button>
            )}

            <div ref={bottomRef} />
          </div>
        </div>

        {canAsk && (
          <div className="border-t border-neutral-200 px-4 py-3 sm:px-6 dark:border-neutral-800">
            <div className="mx-auto max-w-2xl">
              {error && <p className="mb-2 text-xs text-red-600 dark:text-red-400">{error}</p>}
              <div className="flex items-end gap-2">
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      void ask();
                    }
                  }}
                  disabled={busy || waitingForExplanation}
                  rows={2}
                  maxLength={2000}
                  dir="auto"
                  placeholder="Ask anything about this topic: “I didn't get that”, “give me an example”, “why?”…"
                  className="flex-1 resize-none rounded-xl border border-neutral-300 bg-transparent px-3 py-2 text-sm text-neutral-900 placeholder:text-neutral-400 focus:ring-1 focus:ring-neutral-900 focus:outline-none disabled:opacity-60 dark:border-neutral-700 dark:text-neutral-100 dark:focus:ring-neutral-100"
                />
                <button
                  onClick={() => void ask()}
                  disabled={busy || waitingForExplanation || !input.trim()}
                  aria-label="Ask the tutor"
                  className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-neutral-900 text-white transition-opacity disabled:opacity-40 dark:bg-neutral-100 dark:text-neutral-900"
                >
                  {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                </button>
              </div>
              <p className="mt-1.5 text-right text-[11px] text-neutral-400">
                Saved automatically · {session.turn_count} question{session.turn_count === 1 ? "" : "s"} so far
              </p>
            </div>
          </div>
        )}
      </main>

      <AnimatePresence>{viewing && <SourceViewer citation={viewing} onClose={() => setViewing(null)} />}</AnimatePresence>
    </>
  );
}
