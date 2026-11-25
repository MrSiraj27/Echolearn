"use client";

import { useEffect, useRef, useState } from "react";
import { Volume2, Square, Loader2, User, Sparkles, ChevronDown } from "lucide-react";
import { useSpeech } from "@/lib/speech-context";
import { api, ApiError, authFetch } from "@/lib/api";

interface CloneRequestResponse {
  status: "done" | "queued";
  job_id: string | null;
  audio_url: string | null;
  truncated: boolean;
}

interface CloneStatusResponse {
  status: "queued" | "processing" | "done" | "failed";
  audio_url: string | null;
  error_message: string | null;
}

// Audio already fetched this session, keyed by message + voice, so replaying the same
// answer plays instantly instead of repeating the clone request and re-downloading the
// WAV. Blobs (not object URLs) are cached, since stopPlayback() revokes its URL.
const audioCache = new Map<string, Blob>();
const cloneKey = (messageId: string, voiceSampleId: string) => `clone:${voiceSampleId}:${messageId}`;
const speakKey = (messageId: string, voiceId: string | null) => `speak:${voiceId ?? "default"}:${messageId}`;

export function clearClonedAudioCache() {
  for (const key of Array.from(audioCache.keys())) {
    if (key.startsWith("clone:")) audioCache.delete(key);
  }
}

const MY_VOICE = "mine";
const CLONE_POLL_INTERVAL_MS = 3500;
const CLONE_POLL_MAX_MS = 5 * 60 * 1000;
const CLONE_POLL_MAX_ERRORS = 3;

function pickBrowserVoice(
  voices: SpeechSynthesisVoice[],
  preferredURI: string | null
): SpeechSynthesisVoice | undefined {
  const preferred = preferredURI && voices.find((v) => v.voiceURI === preferredURI);
  return (
    preferred ||
    voices.find((v) => v.lang.startsWith("en") && /female|natural|google/i.test(v.name)) ||
    voices.find((v) => v.lang.startsWith("en")) ||
    voices[0]
  );
}

type PlaybackState = "idle" | "loading" | "cloning" | "playing" | "unavailable" | "limited";

export default function ListenButton({ text, messageId }: { text: string; messageId: string }) {
  const {
    speakingId,
    setSpeakingId,
    voiceId,
    hasVoiceSample,
    useMyVoice,
    setUseMyVoice,
    serverVoiceAvailable,
    serverVoices,
    setVoiceId,
    browserVoices,
    browserVoiceURI,
    setBrowserVoiceURI,
    myVoices,
    selectMyVoice,
  } = useSpeech();
  const activeMyVoice = myVoices.find((v) => v.is_active) ?? myVoices[0];
  const [state, setState] = useState<PlaybackState>("idle");
  const [limitMessage, setLimitMessage] = useState<string | null>(null);
  // Neutral note (not an error): e.g. My Voice was unavailable so the standard voice was used.
  const [fallbackNote, setFallbackNote] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const objectUrlRef = useRef<string | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const isActive = speakingId === messageId;

  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  // Another message started playing — stop this one.
  useEffect(() => {
    if (!isActive) {
      stopPlayback();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isActive]);

  useEffect(() => {
    return () => {
      stopPlayback();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function stopPlayback() {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
    }
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = null;
    }
    window.speechSynthesis?.cancel();
    setState((s) => (s === "unavailable" || s === "limited" ? s : "idle"));
  }

  function speakWithBrowserFallback() {
    if (typeof window === "undefined" || !window.speechSynthesis) return;
    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1;
    utterance.pitch = 1;
    const voice = pickBrowserVoice(browserVoices, browserVoiceURI);
    if (voice) utterance.voice = voice;

    utterance.onend = () => setSpeakingId(null);
    utterance.onerror = () => setSpeakingId(null);

    setState("playing");
    window.speechSynthesis.speak(utterance);
  }

  async function playBlob(blob: Blob) {
    const url = URL.createObjectURL(blob);
    objectUrlRef.current = url;
    const audio = new Audio(url);
    audioRef.current = audio;
    audio.onended = () => setSpeakingId(null);
    audio.onerror = () => {
      setState("unavailable");
      setSpeakingId(null);
    };
    setState("playing");
    await audio.play();
  }

  async function playAudioFromUrl(path: string) {
    const res = await authFetch(path);
    if (!res.ok) throw new ApiError(res.status, "Couldn't load cloned audio.");
    const blob = await res.blob();
    audioCache.set(cloneKey(messageId, activeMyVoice?.id ?? ""), blob);
    await playBlob(blob);
  }

  function showError(message: string) {
    // Keep speakingId set: clearing it makes isActive false and hides the message.
    setLimitMessage(message);
    setState("limited");
  }

  function pollCloneStatus(jobId: string) {
    if (pollRef.current) clearInterval(pollRef.current);
    const startedAt = Date.now();
    let errors = 0;
    pollRef.current = setInterval(async () => {
      if (Date.now() - startedAt > CLONE_POLL_MAX_MS) {
        if (pollRef.current) clearInterval(pollRef.current);
        showError("Voice cloning is taking too long. Please try again in a bit.");
        return;
      }
      try {
        const status = await api.get<CloneStatusResponse>(`/voice/clone-status/${jobId}`, { auth: true });
        if (status.status === "done" && status.audio_url) {
          if (pollRef.current) clearInterval(pollRef.current);
          try {
            await playAudioFromUrl(status.audio_url);
          } catch {
            showError("Your cloned audio is ready but couldn't be played. Please try again.");
          }
        } else if (status.status === "failed") {
          if (pollRef.current) clearInterval(pollRef.current);
          // If the voice service itself is unavailable (e.g. out of capacity), read the
          // answer with the standard voice instead of leaving the user with an error.
          const availability = await api
            .get<{ available: boolean; detail: string | null }>("/voice/clone-availability", { auth: true })
            .catch(() => null);
          if (availability && !availability.available) {
            setFallbackNote(availability.detail || status.error_message);
            await playStandardVoice();
          } else {
            showError(status.error_message || "Voice cloning failed.");
          }
        } else {
          errors = 0;
        }
      } catch (err) {
        // Tolerate a couple of transient network errors; a 404 means the job is gone.
        errors += 1;
        if ((err instanceof ApiError && err.status === 404) || errors >= CLONE_POLL_MAX_ERRORS) {
          if (pollRef.current) clearInterval(pollRef.current);
          showError("Couldn't check on your voice clone. Please try again.");
        }
      }
    }, CLONE_POLL_INTERVAL_MS);
  }

  async function handleMyVoiceClick() {
    setSpeakingId(messageId);
    setLimitMessage(null);
    setFallbackNote(null);
    const cached = audioCache.get(cloneKey(messageId, activeMyVoice?.id ?? ""));
    if (cached) {
      await playBlob(cached);
      return;
    }
    setState("loading");
    try {
      const result = await api.post<CloneRequestResponse>(
        "/voice/clone-request",
        { message_id: messageId, voice_sample_id: activeMyVoice?.id },
        { auth: true }
      );
      if (result.status === "done" && result.audio_url) {
        await playAudioFromUrl(result.audio_url);
      } else if (result.status === "queued" && result.job_id) {
        setState("cloning");
        pollCloneStatus(result.job_id);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 503) {
        setFallbackNote(err.detail);
        await playStandardVoice();
      } else if (err instanceof ApiError && [400, 403, 404, 429].includes(err.status)) {
        showError(err.detail);
      } else {
        showError("Couldn't reach the voice service. Please try again.");
      }
    }
  }

  async function handleClick() {
    if (isActive && (state === "playing" || state === "loading" || state === "cloning")) {
      if (pollRef.current) clearInterval(pollRef.current);
      stopPlayback();
      setSpeakingId(null);
      return;
    }

    if (useMyVoice && hasVoiceSample) {
      await handleMyVoiceClick();
      return;
    }
    setFallbackNote(null);
    await playStandardVoice();
  }

  async function playStandardVoice() {
    // Mobile browsers (notably iOS Safari) only allow speechSynthesis.speak() when it's
    // called synchronously inside the click handler — an awaited fetch first (even one
    // that ultimately 503s) breaks that "user gesture" chain and the voice silently never
    // speaks. When we already know the server has no voice installed at all, skip the
    // network round-trip entirely and go straight to the browser voice.
    if (serverVoiceAvailable === false) {
      setSpeakingId(messageId);
      setLimitMessage(null);
      speakWithBrowserFallback();
      return;
    }

    setSpeakingId(messageId);
    setLimitMessage(null);

    const cached = audioCache.get(speakKey(messageId, voiceId));
    if (cached) {
      await playBlob(cached);
      return;
    }
    setState("loading");

    try {
      const res = await authFetch("/voice/speak", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, message_id: messageId, voice_id: voiceId }),
      });

      if (res.status === 429) {
        const data = await res.json().catch(() => ({}));
        showError(data.detail || "You've reached your text-to-speech limit.");
        return;
      }
      if (res.status === 503) {
        setState("unavailable");
        speakWithBrowserFallback();
        return;
      }
      if (!res.ok) throw new ApiError(res.status, "Voice synthesis failed.");

      const blob = await res.blob();
      audioCache.set(speakKey(messageId, voiceId), blob);
      await playBlob(blob);
    } catch {
      // Backend unreachable or synthesis failed — fall back to browser TTS so the
      // button still does something rather than silently failing.
      setState("unavailable");
      speakWithBrowserFallback();
    }
  }

  // Voice picker: My Voice (when a sample is saved), then the server's standard voices, or the
  // browser's own voices when the server has none.
  const voiceOptions: { value: string; label: string; short: string }[] = [];
  for (const v of myVoices) {
    voiceOptions.push({ value: `${MY_VOICE}:${v.id}`, label: `My Voice: ${v.name}`, short: v.name });
  }
  if (serverVoiceAvailable) {
    for (const v of serverVoices) voiceOptions.push({ value: `server:${v.id}`, label: v.label, short: v.label.split(" — ")[0] });
  } else {
    const english = browserVoices.filter((v) => v.lang.startsWith("en"));
    for (const v of (english.length ? english : browserVoices).slice(0, 20)) {
      voiceOptions.push({ value: `browser:${v.voiceURI}`, label: v.name, short: v.name.replace(/^(Microsoft|Google)\s+/, "").split(" ")[0] });
    }
  }
  const standardValue = serverVoiceAvailable
    ? `server:${voiceId}`
    : `browser:${pickBrowserVoice(browserVoices, browserVoiceURI)?.voiceURI ?? ""}`;
  const pickerValue = useMyVoice && hasVoiceSample && activeMyVoice ? `${MY_VOICE}:${activeMyVoice.id}` : standardValue;
  const usingMyVoice = pickerValue.startsWith(`${MY_VOICE}:`);

  function chooseVoice(value: string) {
    if (isActive) {
      stopPlayback();
      setSpeakingId(null);
    }
    if (value.startsWith(`${MY_VOICE}:`)) {
      setUseMyVoice(true);
      const id = value.slice(MY_VOICE.length + 1);
      if (id !== activeMyVoice?.id) selectMyVoice(id).catch(() => showError("Couldn't switch to that voice."));
      return;
    }
    setUseMyVoice(false);
    if (value.startsWith("server:")) setVoiceId(value.slice("server:".length));
    else if (value.startsWith("browser:")) setBrowserVoiceURI(value.slice("browser:".length) || null);
  }

  const isLoading = isActive && state === "loading";
  const isCloning = isActive && state === "cloning";
  const isPlaying = isActive && state === "playing";

  return (
    <span className="inline-flex items-center gap-1.5">
      <button
        onClick={handleClick}
        className="text-xs hover:text-neutral-700 dark:hover:text-neutral-300 transition-colors inline-flex items-center gap-1"
        aria-label={isPlaying ? "Stop reading" : "Read aloud"}
        title={state === "unavailable" ? "Server voice unavailable — using browser voice" : undefined}
      >
        {isLoading || isCloning ? (
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
        ) : isPlaying ? (
          <Square className="h-3.5 w-3.5" />
        ) : (
          <Volume2 className="h-3.5 w-3.5" />
        )}
        {isCloning ? "Generating..." : isLoading ? "Loading..." : isPlaying ? "Stop" : "Listen"}
      </button>

      {voiceOptions.length > 1 && (
        <label
          className={`relative inline-flex items-center gap-1 rounded-full border px-1.5 py-0.5 text-[11px] transition-colors focus-within:ring-2 focus-within:ring-coral/40 ${
            usingMyVoice
              ? "border-neutral-900 text-neutral-900 dark:border-neutral-100 dark:text-neutral-100"
              : "border-neutral-200 text-neutral-500 hover:text-neutral-700 dark:border-neutral-700 dark:hover:text-neutral-300"
          } ${isLoading || isCloning ? "opacity-50" : ""}`}
          title="Choose the voice that reads answers aloud"
        >
          {usingMyVoice ? <Sparkles className="h-3 w-3" /> : <User className="h-3 w-3" />}
          <span className="max-w-[9rem] truncate">{voiceOptions.find((o) => o.value === pickerValue)?.short ?? "Voice"}</span>
          <ChevronDown className="h-3 w-3" />
          <select
            aria-label="Voice for reading answers aloud"
            value={pickerValue}
            disabled={isLoading || isCloning}
            onChange={(e) => chooseVoice(e.target.value)}
            className="absolute inset-0 cursor-pointer opacity-0 disabled:cursor-not-allowed"
          >
            {voiceOptions.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </label>
      )}

      {isCloning && (
        <span className="text-[11px] text-neutral-400">speaking this in your voice…</span>
      )}
      {isActive && fallbackNote && state !== "limited" && (
        <span className="text-[11px] text-neutral-500 dark:text-neutral-400" title={fallbackNote}>
          My Voice unavailable, using standard voice
        </span>
      )}
      {isActive && state === "limited" && limitMessage && (
        <span className="text-xs text-red-600 dark:text-red-400">{limitMessage}</span>
      )}
    </span>
  );
}
