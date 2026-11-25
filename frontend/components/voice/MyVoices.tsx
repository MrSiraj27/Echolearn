"use client";

import { useEffect, useRef, useState } from "react";
import { Check, Loader2, Pause, Pencil, Play, Plus, Trash2, X } from "lucide-react";
import { api, ApiError, authFetch } from "@/lib/api";
import { useSpeech, type MyVoice } from "@/lib/speech-context";
import { clearClonedAudioCache } from "@/components/ListenButton";
import VoiceSampleRecorder from "@/components/VoiceSampleRecorder";

export const MAX_VOICES = 5;

/** The user's saved voices: add several (each with a name), play, choose, rename or delete. */
export default function MyVoices() {
  const { myVoices, refreshVoiceSample, selectMyVoice } = useSpeech();
  const [adding, setAdding] = useState(false);
  const [newName, setNewName] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const urlRef = useRef<string | null>(null);

  useEffect(() => () => stopPreview(), []);

  function stopPreview() {
    audioRef.current?.pause();
    audioRef.current = null;
    if (urlRef.current) URL.revokeObjectURL(urlRef.current);
    urlRef.current = null;
    setPlayingId(null);
  }

  async function togglePreview(v: MyVoice) {
    if (playingId === v.id) {
      stopPreview();
      return;
    }
    stopPreview();
    setError(null);
    try {
      const res = await authFetch(`/voice/samples/${v.id}/audio`);
      if (!res.ok) throw new Error();
      const url = URL.createObjectURL(await res.blob());
      urlRef.current = url;
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => stopPreview();
      setPlayingId(v.id);
      await audio.play();
    } catch {
      stopPreview();
      setError("Couldn't play that voice. Please try again.");
    }
  }

  async function addVoice(wav: Blob) {
    setError(null);
    const form = new FormData();
    form.append("file", new File([wav], "voice_sample.wav", { type: "audio/wav" }));
    form.append("name", newName.trim() || `Voice ${myVoices.length + 1}`);
    form.append("consent", "true");
    let res: Response;
    try {
      res = await authFetch("/voice/samples", { method: "POST", body: form });
    } catch {
      throw new Error("Couldn't reach the server. Check your connection and try again.");
    }
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new ApiError(res.status, data.detail || "Couldn't save this voice. Please try again.");
    }
    setAdding(false);
    setNewName("");
    refreshVoiceSample();
  }

  async function choose(v: MyVoice) {
    if (v.is_active) return;
    setBusyId(v.id);
    setError(null);
    try {
      await selectMyVoice(v.id);
    } catch {
      setError("Couldn't select that voice. Please try again.");
    } finally {
      setBusyId(null);
    }
  }

  async function saveRename(v: MyVoice) {
    const name = renameValue.trim();
    if (!name || name === v.name) {
      setRenamingId(null);
      return;
    }
    setBusyId(v.id);
    try {
      await api.patch(`/voice/samples/${v.id}`, { name }, { auth: true });
      setRenamingId(null);
      refreshVoiceSample();
    } catch {
      setError("Couldn't rename that voice. Please try again.");
    } finally {
      setBusyId(null);
    }
  }

  async function remove(v: MyVoice) {
    if (!window.confirm(`Delete the voice "${v.name}"? This can't be undone.`)) return;
    if (playingId === v.id) stopPreview();
    setBusyId(v.id);
    setError(null);
    try {
      await api.delete(`/voice/samples/${v.id}`, { auth: true });
      clearClonedAudioCache();
      refreshVoiceSample();
    } catch {
      setError("Couldn't delete that voice. Please try again.");
    } finally {
      setBusyId(null);
    }
  }

  const iconBtn =
    "grid h-8 w-8 shrink-0 place-items-center rounded-lg text-neutral-500 transition-colors hover:bg-neutral-100 hover:text-neutral-900 disabled:opacity-50 dark:hover:bg-neutral-800 dark:hover:text-neutral-100";

  return (
    <div className="space-y-3">
      {myVoices.length > 0 && (
        <ul className="divide-y divide-neutral-200 overflow-hidden rounded-xl border border-neutral-200 dark:divide-neutral-800 dark:border-neutral-800">
          {myVoices.map((v) => (
            <li key={v.id} className="flex items-center gap-2 px-3 py-2.5">
              <button
                onClick={() => choose(v)}
                disabled={busyId === v.id}
                aria-pressed={v.is_active}
                aria-label={v.is_active ? `${v.name} is the selected voice` : `Use ${v.name}`}
                className={`grid h-5 w-5 shrink-0 place-items-center rounded-full border transition-colors ${
                  v.is_active
                    ? "border-coral bg-coral text-white"
                    : "border-neutral-300 hover:border-neutral-500 dark:border-neutral-600"
                }`}
              >
                {v.is_active && <Check className="h-3 w-3" />}
              </button>

              <div className="min-w-0 flex-1">
                {renamingId === v.id ? (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      void saveRename(v);
                    }}
                    className="flex items-center gap-1"
                  >
                    <input
                      autoFocus
                      value={renameValue}
                      maxLength={60}
                      onChange={(e) => setRenameValue(e.target.value)}
                      onKeyDown={(e) => e.key === "Escape" && setRenamingId(null)}
                      aria-label="Voice name"
                      className="w-full min-w-0 rounded-md border border-neutral-300 bg-transparent px-2 py-1 text-sm dark:border-neutral-700"
                    />
                    <button type="submit" className={iconBtn} aria-label="Save name">
                      <Check className="h-4 w-4" />
                    </button>
                    <button type="button" onClick={() => setRenamingId(null)} className={iconBtn} aria-label="Cancel rename">
                      <X className="h-4 w-4" />
                    </button>
                  </form>
                ) : (
                  <button onClick={() => choose(v)} className="block w-full min-w-0 text-left">
                    <span className="block truncate text-sm font-medium text-neutral-900 dark:text-neutral-100">{v.name}</span>
                    <span className="block text-xs text-neutral-500 dark:text-neutral-400">
                      {v.is_active ? "Selected · reads your answers" : "Tap to use this voice"}
                      {v.duration_seconds ? ` · ${Math.round(v.duration_seconds)}s sample` : ""}
                    </span>
                  </button>
                )}
              </div>

              {renamingId !== v.id && (
                <>
                  {busyId === v.id && <Loader2 className="h-4 w-4 animate-spin text-neutral-400" />}
                  <button onClick={() => togglePreview(v)} className={iconBtn} aria-label={playingId === v.id ? `Stop ${v.name}` : `Play ${v.name}`}>
                    {playingId === v.id ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
                  </button>
                  <button
                    onClick={() => {
                      setRenamingId(v.id);
                      setRenameValue(v.name);
                    }}
                    className={iconBtn}
                    aria-label={`Rename ${v.name}`}
                  >
                    <Pencil className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => remove(v)}
                    disabled={busyId === v.id}
                    className={`${iconBtn} hover:!text-red-600`}
                    aria-label={`Delete ${v.name}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </>
              )}
            </li>
          ))}
        </ul>
      )}

      {adding || myVoices.length === 0 ? (
        <div className="space-y-3 rounded-xl border border-dashed border-neutral-300 p-3 dark:border-neutral-700">
          <label className="block">
            <span className="mb-1 block text-xs font-medium text-neutral-700 dark:text-neutral-300">Voice name</span>
            <input
              value={newName}
              maxLength={60}
              onChange={(e) => setNewName(e.target.value)}
              placeholder={myVoices.length === 0 ? "My Voice" : `e.g. Calm voice, Urdu voice, Voice ${myVoices.length + 1}`}
              className="w-full rounded-lg border border-neutral-300 bg-transparent px-3 py-2 text-sm dark:border-neutral-700"
            />
          </label>
          <VoiceSampleRecorder onSubmit={addVoice} onCancel={myVoices.length > 0 ? () => setAdding(false) : undefined} />
        </div>
      ) : myVoices.length < MAX_VOICES ? (
        <button
          onClick={() => setAdding(true)}
          className="flex items-center gap-1.5 rounded-lg border border-neutral-300 px-3 py-1.5 text-xs font-medium hover:bg-neutral-50 dark:border-neutral-700 dark:hover:bg-neutral-800"
        >
          <Plus className="h-3.5 w-3.5" />
          Add another voice
        </button>
      ) : (
        <p className="text-xs text-neutral-500 dark:text-neutral-400">
          You have {MAX_VOICES} voices, the most you can keep. Delete one to add another.
        </p>
      )}

      {error && <p className="text-xs text-red-600 dark:text-red-400">{error}</p>}
    </div>
  );
}
