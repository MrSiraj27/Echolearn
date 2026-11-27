"use client";

import { useEffect, useRef, useState } from "react";
import { Loader2, Square, Volume2 } from "lucide-react";
import { authFetch } from "@/lib/api";
import { useSpeech } from "@/lib/speech-context";
import type { TextBlock } from "@/lib/reader";

// Audio already made this session, keyed by page + voice, so replaying a page is instant.
const pageAudioCache = new Map<string, Blob>();

// The server voice (Piper on the CPU) takes about as long to make speech as the speech lasts,
// so a whole page in one request would mean a long silence first. The first part is short so
// reading starts soon; each later part is made while the previous one plays.
const FIRST_PART_CHARS = 160;
const PART_CHARS = 260;

/** The page as it should be spoken: headings, paragraphs and list items, without code. */
export function speakableText(text: string, blocks: TextBlock[]): string {
  return blocks
    .filter((b) => b.kind !== "code")
    .map((b) => {
      const t = text.slice(b.start, b.end);
      if (b.kind === "list") return t.split("\n").map((l) => l.replace(/^•\s*/, "")).join(". ");
      return t;
    })
    .map((t) => t.replace(/\s+/g, " ").trim())
    .filter(Boolean)
    .map((t) => (/[.!?:;]$/.test(t) ? t : `${t}.`))
    .join("\n");
}

function splitParts(text: string): string[] {
  const sentences = text.split(/(?<=[.!?])\s+/);
  const parts: string[] = [];
  let cur = "";
  for (const s of sentences) {
    const limit = parts.length === 0 ? FIRST_PART_CHARS : PART_CHARS;
    if (cur.length >= 80 && cur.length + s.length + 1 > limit) {
      parts.push(cur);
      cur = "";
    }
    cur = cur ? `${cur} ${s}` : s;
    while (cur.length > PART_CHARS) {
      // A very long sentence: break it at the last space (or comma) before the limit.
      const cut = Math.max(cur.lastIndexOf(", ", PART_CHARS) + 1, cur.lastIndexOf(" ", PART_CHARS));
      const at = cut > PART_CHARS / 2 ? cut : PART_CHARS;
      parts.push(cur.slice(0, at).trim());
      cur = cur.slice(at).trim();
    }
  }
  if (cur) parts.push(cur);
  return parts;
}

type State = "idle" | "loading" | "playing";

/** "Read page" button: reads the current page aloud in the standard voice; click again to stop. */
export default function ReadPageAloud({
  pageKey,
  text,
  blocks,
  compact = false,
}: {
  pageKey: string;
  text: string;
  blocks: TextBlock[];
  compact?: boolean;
}) {
  const { speakingId, setSpeakingId, voiceId, serverVoiceAvailable, browserVoices, browserVoiceURI } = useSpeech();
  const [state, setState] = useState<State>("idle");
  const [error, setError] = useState<string | null>(null);
  const myId = `page:${pageKey}`;
  const runRef = useRef(0); // bumps on every start/stop so a stale run stops itself
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const urlRef = useRef<string | null>(null);

  const resolveRef = useRef<(() => void) | null>(null);
  // All parts of one page read share this key, so the server counts the read as one use.
  const readKeyRef = useRef("");

  /** Silence any audio and end the current run. Safe inside effects: sets no state. */
  function halt() {
    runRef.current += 1;
    audioRef.current?.pause();
    audioRef.current = null;
    if (urlRef.current) URL.revokeObjectURL(urlRef.current);
    urlRef.current = null;
    resolveRef.current?.();
    resolveRef.current = null;
    if (typeof window !== "undefined") window.speechSynthesis?.cancel();
  }

  function stop() {
    halt();
    setState("idle");
  }

  // Another read-aloud (an answer, or another page) took over: go quiet. The parent remounts
  // this button per page (key), so turning the page also stops it through the unmount below.
  useEffect(() => {
    if (speakingId !== myId) halt();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speakingId]);
  useEffect(() => () => halt(), []);

  async function fetchPart(part: string, index: number): Promise<Blob> {
    const key = `${voiceId}:${pageKey}:${index}`;
    const cached = pageAudioCache.get(key);
    if (cached) return cached;
    const res = await authFetch("/voice/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: part, voice_id: voiceId, read_key: readKeyRef.current }),
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw Object.assign(new Error(data.detail || "Couldn't read this page aloud."), { status: res.status });
    }
    const blob = await res.blob();
    pageAudioCache.set(key, blob);
    return blob;
  }

  function playBlob(blob: Blob, run: number): Promise<void> {
    return new Promise((resolve, reject) => {
      if (run !== runRef.current) return resolve();
      const url = URL.createObjectURL(blob);
      urlRef.current = url;
      const audio = new Audio(url);
      audioRef.current = audio;
      resolveRef.current = resolve;
      audio.onended = () => {
        URL.revokeObjectURL(url);
        resolveRef.current = null;
        resolve();
      };
      audio.onerror = () => reject(new Error("Couldn't play the audio."));
      setState("playing");
      audio.play().catch(reject);
    });
  }

  function readWithBrowser(spoken: string) {
    const synth = window.speechSynthesis;
    if (!synth) {
      setError("Reading aloud isn't supported in this browser.");
      setState("idle");
      return;
    }
    synth.cancel();
    const u = new SpeechSynthesisUtterance(spoken);
    const voice =
      browserVoices.find((v) => v.voiceURI === browserVoiceURI) ??
      browserVoices.find((v) => v.lang.startsWith("en") && /natural|google|female/i.test(v.name)) ??
      browserVoices.find((v) => v.lang.startsWith("en"));
    if (voice) u.voice = voice;
    u.onend = () => {
      setState("idle");
      setSpeakingId(null);
    };
    u.onerror = () => setState("idle");
    setState("playing");
    synth.speak(u);
  }

  async function start() {
    const spoken = speakableText(text, blocks);
    if (!spoken) {
      setError("There's no text on this page to read.");
      return;
    }
    stop();
    const run = runRef.current;
    readKeyRef.current = `${pageKey}:${Date.now()}`;
    setError(null);
    setSpeakingId(myId);

    // No server voice installed: the browser's own voice is the best available.
    if (serverVoiceAvailable === false) {
      readWithBrowser(spoken);
      return;
    }

    setState("loading");
    const parts = splitParts(spoken);
    try {
      // Make the parts one after another from the start (the server voice works at about the
      // pace of speech), so each part is usually ready by the time the previous one ends.
      const ready: Promise<Blob>[] = [];
      parts.forEach((part, i) => {
        const prev = i === 0 ? Promise.resolve() : ready[i - 1].then(() => undefined);
        ready.push(
          prev.then(() => {
            if (run !== runRef.current) throw Object.assign(new Error("stopped"), { stopped: true });
            return fetchPart(part, i);
          })
        );
      });
      ready.forEach((p) => p.catch(() => {})); // failures are handled when each part is awaited
      for (let i = 0; i < parts.length; i++) {
        const blob = await ready[i];
        if (run !== runRef.current) return;
        await playBlob(blob, run);
        if (run !== runRef.current) return;
        if (i + 1 < parts.length) setState("loading");
      }
      setState("idle");
      setSpeakingId(null);
    } catch (err) {
      if (run !== runRef.current) return;
      const status = (err as { status?: number }).status;
      if (status === 503 || status === 502) {
        // The server voice isn't available right now: fall back to the browser's voice.
        readWithBrowser(spoken);
        return;
      }
      setState("idle");
      setSpeakingId(null);
      setError(err instanceof Error ? err.message : "Couldn't read this page aloud.");
    }
  }

  // Only this page's own reading counts as active; anything else speaking means this one stopped.
  const active = state !== "idle" && speakingId === myId;
  return (
    <span className="inline-flex items-center gap-2">
      <button
        onClick={() => (active ? (stop(), setSpeakingId(null)) : start())}
        aria-pressed={active}
        aria-label={active ? "Stop reading this page" : "Read this page aloud"}
        title={active ? "Stop reading" : "Read this page aloud"}
        className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors ${
          active
            ? "border-coral bg-coral text-white hover:bg-coral/90"
            : "border-neutral-200 text-neutral-700 hover:bg-neutral-100 dark:border-neutral-700 dark:text-neutral-200 dark:hover:bg-neutral-800"
        }`}
      >
        {active && state === "loading" ? (
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
        ) : active ? (
          <Square className="h-3.5 w-3.5" />
        ) : (
          <Volume2 className="h-3.5 w-3.5" />
        )}
        {!compact && (active ? "Stop" : "Read page")}
      </button>
      {error && <span className="text-[11px] text-red-600 dark:text-red-400">{error}</span>}
    </span>
  );
}
