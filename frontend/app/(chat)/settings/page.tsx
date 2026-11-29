"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft, Check } from "lucide-react";
import { api } from "@/lib/api";
import { useSpeech } from "@/lib/speech-context";
import { useChatStore } from "@/lib/chat-store";
import { useMe } from "@/lib/me";
import { AppLanguage, ReviewSettingsResponse } from "@/lib/types";
import { MAX_SAMPLE_SECONDS, MIN_SAMPLE_SECONDS } from "@/components/VoiceSampleRecorder";
import MyVoices, { MAX_VOICES } from "@/components/voice/MyVoices";


interface MyUsageResponse {
  quotas: { key: string; limit: number | boolean | null; current_usage: number; resets_in_human: string | null }[];
  has_voice_sample: boolean;
}

export default function SettingsPage() {
  const me = useMe();
  const isTeacher = Boolean(me?.is_teacher); // teachers don't get My Voice (voice cloning)
  const router = useRouter();
  const { myVoices, browserVoices, browserVoiceURI, setBrowserVoiceURI, serverVoiceAvailable } = useSpeech();
  const [usage, setUsage] = useState<MyUsageResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cloneAvailable, setCloneAvailable] = useState(true);
  const [cloneDetail, setCloneDetail] = useState<string | null>(null);
  const [pregenerate, setPregenerate] = useState(false);

  const preferredLanguage = useChatStore((s) => s.preferredLanguage);
  const loadPreferences = useChatStore((s) => s.loadPreferences);
  const setPreferredLanguage = useChatStore((s) => s.setPreferredLanguage);
  const [languageError, setLanguageError] = useState<string | null>(null);

  const [dailyCap, setDailyCap] = useState<number | null>(null);
  const [dailyCapInput, setDailyCapInput] = useState("");
  const [savingCap, setSavingCap] = useState(false);
  const [capSaved, setCapSaved] = useState(false);

  function loadUsage() {
    api
      .get<MyUsageResponse>("/users/me/usage", { auth: true })
      .then((data) => {
        setUsage(data);
        if (data.has_voice_sample) {
          api
            .get<{ pregenerate: boolean }>("/voice/sample", { auth: true })
            .then((r) => setPregenerate(r.pregenerate))
            .catch(() => {});
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadUsage();
    api
      .get<{ available: boolean; detail: string | null }>("/voice/clone-availability", { auth: true })
      .then((r) => {
        setCloneAvailable(r.available);
        setCloneDetail(r.detail);
      })
      .catch(() => {});
    api
      .get<ReviewSettingsResponse>("/review/settings", { auth: true })
      .then((s) => {
        setDailyCap(s.daily_cap);
        setDailyCapInput(String(s.daily_cap));
      })
      .catch(() => {});
  }, []);

  async function saveDailyCap() {
    const n = parseInt(dailyCapInput, 10);
    if (isNaN(n) || n < 5 || n > 50) return;
    setSavingCap(true);
    try {
      const res = await api.patch<ReviewSettingsResponse>("/review/settings", { daily_cap: n }, { auth: true });
      setDailyCap(res.daily_cap);
      setCapSaved(true);
      setTimeout(() => setCapSaved(false), 1500);
    } finally {
      setSavingCap(false);
    }
  }

  useEffect(() => {
    loadPreferences().catch(() => {});
  }, [loadPreferences]);

  async function chooseLanguage(language: AppLanguage) {
    setLanguageError(null);
    try {
      await setPreferredLanguage(language);
    } catch {
      setLanguageError("Couldn't save that setting. Please try again.");
    }
  }

  const languageQuota = usage?.quotas.find((q) => q.key === "language_explanations_per_day");
  const cloneQuota = usage?.quotas.find((q) => q.key === "voice_clone_uses_per_day");
  const cloningLocked = cloneQuota ? cloneQuota.limit === 0 : false;

  async function togglePregenerate() {
    const next = !pregenerate;
    setPregenerate(next);
    try {
      await api.patch("/voice/pregenerate", { enabled: next }, { auth: true });
    } catch {
      setPregenerate(!next);
      setError("Couldn't save that setting. Please try again.");
    }
  }

  return (
    <>
      <main className="flex-1 min-w-0 overflow-y-auto">
        <div className="max-w-2xl mx-auto px-6 py-10">
          <button
            onClick={() => router.back()}
            className="flex items-center gap-1 text-xs text-neutral-400 hover:text-neutral-700 dark:hover:text-neutral-200 mb-6"
          >
            <ArrowLeft className="h-3 w-3" />
            Back
          </button>

          <h1 className="text-2xl font-semibold tracking-tight text-neutral-900 dark:text-neutral-100 mb-2">Settings</h1>
          <p className="text-sm text-neutral-500 dark:text-neutral-400 mb-8">Manage your account preferences.</p>

          <section id="voice" className="scroll-mt-6 rounded-2xl border border-neutral-200 dark:border-neutral-800 p-6 mb-6">
            <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-1">Read-Aloud Voice</h2>
            <p className="text-xs text-neutral-500 dark:text-neutral-400 mb-4">
              {serverVoiceAvailable === false
                ? "Answers are read aloud using your device's own voices. Pick one below."
                : "Used when the server voice is unavailable, or on devices (like most phones) where it's used by default."}
            </p>
            {browserVoices.length > 0 ? (
              <select
                value={browserVoiceURI ?? ""}
                onChange={(e) => setBrowserVoiceURI(e.target.value || null)}
                className="w-full text-sm border border-neutral-300 dark:border-neutral-700 dark:bg-neutral-900 rounded-lg px-3 py-2"
              >
                <option value="">Auto (best available)</option>
                {browserVoices
                  .filter((v) => v.lang.toLowerCase().startsWith("en"))
                  .map((v) => (
                    <option key={v.voiceURI} value={v.voiceURI}>
                      {v.name} ({v.lang})
                    </option>
                  ))}
              </select>
            ) : (
              <p className="text-xs text-neutral-400">
                No voices found yet — your browser may still be loading them, or voice output isn&apos;t supported
                here.
              </p>
            )}
          </section>

          {!isTeacher && (
          <>
          <section className="rounded-2xl border border-neutral-200 dark:border-neutral-800 p-6 relative">
            <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-1">My Voices</h2>
            <p className="text-xs text-neutral-500 dark:text-neutral-400 mb-5">
              Save up to {MAX_VOICES} voices, each a short ({MIN_SAMPLE_SECONDS}-{MAX_SAMPLE_SECONDS} second) recording
              or upload, and choose which one reads your answers. You can also switch voice under any answer in chat.
              Only use your own voice, or one you have permission to use.
            </p>

            {cloningLocked && (
              <div className="absolute inset-0 rounded-2xl bg-white/80 dark:bg-neutral-950/80 backdrop-blur-[1px] flex flex-col items-center justify-center gap-3 z-10">
                <p className="text-sm text-neutral-600 dark:text-neutral-300">Voice cloning is a Pro feature.</p>
                <a
                  href="/upgrade"
                  className="text-xs font-medium bg-neutral-900 dark:bg-neutral-100 text-white dark:text-neutral-900 rounded-lg px-3 py-1.5 hover:bg-neutral-800 dark:hover:bg-white transition-colors"
                >
                  Upgrade to Pro to unlock voice cloning
                </a>
              </div>
            )}

            {!loading && (
              <div className={cloningLocked ? "opacity-40 pointer-events-none select-none" : ""}>
                {!cloneAvailable && (
                  <p className="text-xs text-amber-600 dark:text-amber-400 mb-3">
                    {cloneDetail && !/set up/i.test(cloneDetail)
                      ? "\"My Voice\" is temporarily unavailable, so answers use the standard voice for now. Your voices are kept; try again later."
                      : "Voice cloning isn't set up on this server yet, so \"My Voice\" is unavailable. You can still save voices."}
                  </p>
                )}
                <MyVoices />
                {myVoices.length > 0 && (
                  <label className="mt-3 flex items-start gap-3 cursor-pointer rounded-xl border border-neutral-200 dark:border-neutral-800 p-3">
                    <input
                      type="checkbox"
                      checked={pregenerate}
                      onChange={togglePregenerate}
                      className="mt-0.5 h-4 w-4 accent-neutral-900 dark:accent-neutral-100"
                    />
                    <span>
                      <span className="block text-xs font-medium text-neutral-900 dark:text-neutral-100">
                        Pre-generate my voice for new answers
                      </span>
                      <span className="block text-xs text-neutral-500 dark:text-neutral-400 mt-0.5">
                        Reads each new reply in your selected voice in the background so Listen is usually instant.
                        Counts toward your daily voice-clone limit even for answers you never play.
                      </span>
                    </span>
                  </label>
                )}

                {error && <p className="text-xs text-red-600 dark:text-red-400 mt-3">{error}</p>}

                {cloneQuota && (
                  <p className="text-xs text-neutral-400 mt-4">
                    {typeof cloneQuota.limit === "number"
                      ? `${Math.max(0, cloneQuota.limit - cloneQuota.current_usage)}/${cloneQuota.limit} clones left today`
                      : "Unlimited clones"}
                    {cloneQuota.resets_in_human && cloneQuota.current_usage > 0 && ` · resets in ${cloneQuota.resets_in_human}`}
                  </p>
                )}
              </div>
            )}
          </section>
          </>
          )}

          <section className="rounded-2xl border border-neutral-200 dark:border-neutral-800 p-6 mt-6">
            <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-1">Preferred language</h2>
            <p className="text-xs text-neutral-500 dark:text-neutral-400 mb-4">
              Get each new answer explained in Urdu or Roman Urdu automatically, right after the English answer.
              You can still switch any answer between languages with the buttons under it.
            </p>
            <div className="inline-flex rounded-lg bg-neutral-100 dark:bg-neutral-800 p-0.5">
              {(
                [
                  ["en", "English"],
                  ["ur", "اردو"],
                  ["roman_ur", "Roman Urdu"],
                ] as [AppLanguage, string][]
              ).map(([value, label]) => (
                <button
                  key={value}
                  onClick={() => chooseLanguage(value)}
                  aria-pressed={preferredLanguage === value}
                  className={`text-xs px-3 py-1.5 rounded-md transition-colors ${
                    preferredLanguage === value
                      ? "bg-white dark:bg-neutral-700 text-neutral-900 dark:text-neutral-100 shadow-sm font-medium"
                      : "text-neutral-500 dark:text-neutral-400 hover:text-neutral-800 dark:hover:text-neutral-200"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
            {languageQuota && languageQuota.limit !== null && (
              <p className="text-xs text-neutral-400 mt-3">
                {languageQuota.current_usage} of {String(languageQuota.limit)} explanations used today
                {languageQuota.resets_in_human ? ` · resets in ${languageQuota.resets_in_human}` : ""}
              </p>
            )}
            {languageError && <p className="text-xs text-red-600 dark:text-red-400 mt-2">{languageError}</p>}
          </section>

          {!isTeacher && (
          <section className="rounded-2xl border border-neutral-200 dark:border-neutral-800 p-6 mt-6">
            <h2 className="text-sm font-semibold text-neutral-900 dark:text-neutral-100 mb-1">Daily Review</h2>
            <p className="text-xs text-neutral-500 dark:text-neutral-400 mb-5">
              How many spaced-repetition flashcards show up in your Daily Review session at once.
            </p>
            <div className="flex items-center gap-2">
              <input
                type="number"
                min={5}
                max={50}
                value={dailyCapInput}
                onChange={(e) => setDailyCapInput(e.target.value)}
                className="w-24 text-sm rounded-lg border border-neutral-300 dark:border-neutral-700 bg-transparent px-3 py-1.5 text-neutral-900 dark:text-neutral-100 focus:outline-none focus:ring-1 focus:ring-neutral-900 dark:focus:ring-neutral-100"
              />
              <span className="text-xs text-neutral-400">cards / day (5-50)</span>
              <button
                onClick={saveDailyCap}
                disabled={savingCap || dailyCap === null}
                className="flex items-center gap-1.5 text-xs font-medium bg-neutral-900 dark:bg-neutral-100 text-white dark:text-neutral-900 rounded-lg px-3 py-1.5 hover:bg-neutral-800 dark:hover:bg-white disabled:opacity-50"
              >
                {capSaved ? <Check className="h-3.5 w-3.5" /> : null}
                Save
              </button>
            </div>
          </section>
          )}
        </div>
      </main>
    </>
  );
}
