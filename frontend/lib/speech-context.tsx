"use client";

import { createContext, useContext, useState, ReactNode, useCallback, useEffect } from "react";
import { useAuth } from "./auth-context";

const VOICE_ID_STORAGE_KEY = "echolearn_voice_id";
const DEFAULT_VOICE_ID = "lessac";
const RECOGNITION_LANG_STORAGE_KEY = "echolearn_recognition_lang";
const DEFAULT_RECOGNITION_LANG = "en-US";
const BROWSER_VOICE_STORAGE_KEY = "echolearn_browser_voice_uri";
const USE_MY_VOICE_STORAGE_KEY = "echolearn_use_my_voice";

export interface MyVoice {
  id: string;
  name: string;
  is_active: boolean;
  duration_seconds: number | null;
}

export interface ServerVoice {
  id: string;
  label: string;
}

export const RECOGNITION_LANGUAGES = [
  { code: "en-US", label: "English (US)" },
  { code: "en-GB", label: "English (UK)" },
  { code: "es-ES", label: "Spanish" },
  { code: "fr-FR", label: "French" },
  { code: "de-DE", label: "German" },
  { code: "hi-IN", label: "Hindi" },
  { code: "ur-PK", label: "Urdu" },
  { code: "ar-SA", label: "Arabic" },
  { code: "zh-CN", label: "Chinese (Mandarin)" },
];

interface SpeechContextValue {
  speakingId: string | null;
  setSpeakingId: (id: string | null) => void;
  voiceId: string;
  setVoiceId: (id: string) => void;
  recognitionLang: string;
  setRecognitionLang: (lang: string) => void;
  hasVoiceSample: boolean;
  refreshVoiceSample: () => void;
  // The user's saved voices ("My Voices"); the active one reads answers by default.
  myVoices: MyVoice[];
  selectMyVoice: (id: string) => Promise<void>;
  useMyVoice: boolean;
  setUseMyVoice: (v: boolean) => void;
  // Whether the server has any default (non-cloned) voice installed at all. Checked once
  // at mount rather than per click: mobile browsers (notably iOS Safari) only allow
  // speechSynthesis.speak() when it's called synchronously inside the click handler, not
  // after an awaited network request — so ListenButton needs to know *before* the click
  // whether it should skip straight to the browser voice instead of trying the server first.
  serverVoiceAvailable: boolean | null; // null = not checked yet
  // The standard voices the server can read with (Piper), for the voice picker in chat.
  serverVoices: ServerVoice[];
  // The browser's own installed voices (Web Speech API) — used both as ListenButton's
  // fallback and, on this deployment (no server voice at all), as the actual voice
  // picker: most phones/computers ship several voices, and picking one costs the server
  // nothing, unlike a Piper voice, which needs 60-180MB of RAM per voice.
  browserVoices: SpeechSynthesisVoice[];
  browserVoiceURI: string | null; // null = auto-pick
  setBrowserVoiceURI: (uri: string | null) => void;
}

const SpeechContext = createContext<SpeechContextValue | undefined>(undefined);

export function SpeechProvider({ children }: { children: ReactNode }) {
  const [speakingId, setSpeakingIdState] = useState<string | null>(null);
  const [voiceId, setVoiceIdState] = useState<string>(DEFAULT_VOICE_ID);
  const [recognitionLang, setRecognitionLangState] = useState<string>(DEFAULT_RECOGNITION_LANG);
  const [hasVoiceSample, setHasVoiceSample] = useState(false);
  const [myVoices, setMyVoices] = useState<MyVoice[]>([]);
  const [useMyVoice, setUseMyVoiceState] = useState(false);
  const [serverVoiceAvailable, setServerVoiceAvailable] = useState<boolean | null>(null);
  const [serverVoices, setServerVoices] = useState<ServerVoice[]>([]);
  const [browserVoices, setBrowserVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [browserVoiceURI, setBrowserVoiceURIState] = useState<string | null>(null);

  useEffect(() => {
    try {
      const stored = localStorage.getItem(VOICE_ID_STORAGE_KEY);
      if (stored) setVoiceIdState(stored);
      const storedLang = localStorage.getItem(RECOGNITION_LANG_STORAGE_KEY);
      if (storedLang) setRecognitionLangState(storedLang);
      const storedBrowserVoice = localStorage.getItem(BROWSER_VOICE_STORAGE_KEY);
      if (storedBrowserVoice) setBrowserVoiceURIState(storedBrowserVoice);
      if (localStorage.getItem(USE_MY_VOICE_STORAGE_KEY) === "1") setUseMyVoiceState(true);
    } catch {
      // localStorage unavailable — fall back to the defaults.
    }
  }, []);

  useEffect(() => {
    if (typeof window === "undefined" || !window.speechSynthesis) return;
    function loadVoices() {
      setBrowserVoices(window.speechSynthesis.getVoices());
    }
    loadVoices();
    window.speechSynthesis.addEventListener("voiceschanged", loadVoices);
    return () => window.speechSynthesis.removeEventListener("voiceschanged", loadVoices);
  }, []);

  const refreshVoiceSample = useCallback(() => {
    import("@/lib/api").then(({ api }) => {
      api
        .get<MyVoice[]>("/voice/samples", { auth: true })
        .then((voices) => {
          setMyVoices(voices);
          setHasVoiceSample(voices.length > 0);
        })
        .catch(() => {
          setMyVoices([]);
          setHasVoiceSample(false);
        });
    });
  }, []);

  const selectMyVoice = useCallback(async (id: string) => {
    const { api } = await import("@/lib/api");
    await api.patch("/voice/samples/" + id, { active: true }, { auth: true });
    setMyVoices((list) => list.map((v) => ({ ...v, is_active: v.id === id })));
  }, []);

  // Only ask once someone is signed in: public pages (home, login) would otherwise get a 401.
  const { isAuthenticated } = useAuth();
  useEffect(() => {
    if (isAuthenticated) refreshVoiceSample();
  }, [isAuthenticated, refreshVoiceSample]);

  useEffect(() => {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
    fetch(`${apiUrl}/voice/voices`)
      .then((res) => (res.ok ? res.json() : []))
      .then((voices: unknown) => {
        const list = Array.isArray(voices) ? (voices as ServerVoice[]) : [];
        setServerVoices(list);
        setServerVoiceAvailable(list.length > 0);
      })
      .catch(() => setServerVoiceAvailable(false));
  }, []);

  const setSpeakingId = useCallback((id: string | null) => {
    setSpeakingIdState(id);
  }, []);

  const setVoiceId = useCallback((id: string) => {
    setVoiceIdState(id);
    try {
      localStorage.setItem(VOICE_ID_STORAGE_KEY, id);
    } catch {
      // ignore
    }
  }, []);

  const setUseMyVoice = useCallback((v: boolean) => {
    setUseMyVoiceState(v);
    try {
      localStorage.setItem(USE_MY_VOICE_STORAGE_KEY, v ? "1" : "0");
    } catch {
      // ignore
    }
  }, []);

  const setBrowserVoiceURI = useCallback((uri: string | null) => {
    setBrowserVoiceURIState(uri);
    try {
      if (uri) localStorage.setItem(BROWSER_VOICE_STORAGE_KEY, uri);
      else localStorage.removeItem(BROWSER_VOICE_STORAGE_KEY);
    } catch {
      // ignore
    }
  }, []);

  const setRecognitionLang = useCallback((lang: string) => {
    setRecognitionLangState(lang);
    try {
      localStorage.setItem(RECOGNITION_LANG_STORAGE_KEY, lang);
    } catch {
      // ignore
    }
  }, []);

  return (
    <SpeechContext.Provider
      value={{
        speakingId,
        setSpeakingId,
        voiceId,
        setVoiceId,
        recognitionLang,
        setRecognitionLang,
        hasVoiceSample: isAuthenticated && hasVoiceSample,
        refreshVoiceSample,
        myVoices: isAuthenticated ? myVoices : [],
        selectMyVoice,
        useMyVoice,
        setUseMyVoice,
        serverVoiceAvailable,
        serverVoices,
        browserVoices,
        browserVoiceURI,
        setBrowserVoiceURI,
      }}
    >
      {children}
    </SpeechContext.Provider>
  );
}

export function useSpeech() {
  const ctx = useContext(SpeechContext);
  if (!ctx) throw new Error("useSpeech must be used within SpeechProvider");
  return ctx;
}
