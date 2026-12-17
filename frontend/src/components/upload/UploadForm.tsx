"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { chosenExercise, loadPrescribedExercises } from "@/lib/my-program";
import { usePolledData } from "@/lib/usePolledData";
import {
  checkVideoDuration,
  checkVideoFile,
  missingSteps,
  readVideoDuration,
  type SelectedVideo,
  uploadErrorMessage,
} from "@/lib/video-checks";
import type { Exercise } from "@/types/contracts";
import { buttonClass } from "../ui/button";
import { Icon } from "../ui/Icon";
import { ProgressBar } from "../ui/ProgressBar";
import { ExercisePicker } from "./ExercisePicker";
import { FramingTips } from "./FramingTips";
import { VideoPicker } from "./VideoPicker";

/**
 * Envoi d'une vidéo par le patient : exercice, consignes de cadrage, contrôles avant envoi, consentement,
 * envoi direct du navigateur vers l'API (jamais via une route Next.js) avec barre de progression.
 * `initialExercise` : exercice présélectionné depuis « Mon programme » (le patient peut en changer).
 */
const never = () => false;

const STEPS = ["Choisir la vidéo", "Envoi", "Analyse"] as const;

/** Étapes Choisir → Envoi → Analyse ; l'analyse se suit ensuite sur la page de la séance (statut rafraîchi). */
function UploadSteps({ current }: Readonly<{ current: number }>) {
  return (
    <ol className="flex flex-wrap gap-x-8 gap-y-2" aria-label="Étapes de l'envoi">
      {STEPS.map((step, i) => {
        let state: "done" | "now" | "next" = "next";
        if (i < current) state = "done";
        else if (i === current) state = "now";
        let dot = "ring-1 ring-line";
        if (state === "done") dot = "bg-tape text-white";
        else if (state === "now") dot = "bg-ink text-white";
        return (
          <li
            key={step}
            aria-current={state === "now" ? "step" : undefined}
            className={`flex items-center gap-2 text-sm ${state === "next" ? "text-ink-soft" : "text-ink"}`}
          >
            <span className={`tnum grid size-7 place-items-center rounded-full text-xs font-[700] ${dot}`}>
              {state === "done" ? <Icon name="check" width={14} height={14} strokeWidth={2.4} /> : i + 1}
            </span>
            {step}
          </li>
        );
      })}
    </ol>
  );
}

export function UploadForm({ initialExercise = null }: Readonly<{ initialExercise?: Exercise | null }>) {
  const router = useRouter();
  const [choice, setChoice] = useState<Exercise | null>(initialExercise);
  // Exercices du programme : l'API refuse les autres (409 EXERCISE_NOT_IN_PROGRAM). null : inconnu, rien de grisé.
  const { data: prescribed } = usePolledData(loadPrescribedExercises, never);
  const allowed = prescribed?.exercises ?? null;
  const exercise = chosenExercise(choice, allowed);
  const noProgram = allowed?.length === 0;
  const [selected, setSelected] = useState<SelectedVideo | null>(null);
  const [consent, setConsent] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const abort = useRef<AbortController | null>(null);
  const selection = useRef(0); // ignore la lecture de durée d'un fichier remplacé entre-temps

  // Libère l'URL locale de l'aperçu quand la vidéo change ou que la page se ferme.
  const previewUrl = selected?.previewUrl;
  useEffect(
    () => () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    },
    [previewUrl],
  );
  useEffect(() => () => abort.current?.abort(), []);

  async function onSelect(file: File) {
    setError(null);
    const current = ++selection.current;
    const problems = checkVideoFile(file);
    if (problems.length > 0) {
      setSelected({ file, previewUrl: null, problems, durationState: "skipped", durationS: null });
      return;
    }
    setSelected({ file, previewUrl: URL.createObjectURL(file), problems, durationState: "reading", durationS: null });
    try {
      const durationS = await readVideoDuration(file);
      if (current !== selection.current) return;
      const tooLong = checkVideoDuration(durationS);
      setSelected((s) => s && { ...s, durationS, durationState: "ok", problems: tooLong ? [tooLong] : [] });
    } catch {
      if (current !== selection.current) return;
      setSelected((s) => s && { ...s, durationState: "unknown" });
    }
  }

  const missing = noProgram
    ? ["avoir un exercice prescrit par votre kinésithérapeute"]
    : missingSteps(exercise, selected, consent);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (missing.length > 0 || !exercise || !selected || uploading) return;
    const controller = new AbortController();
    abort.current = controller;
    setUploading(true);
    setProgress(0);
    setError(null);
    try {
      const video = await api.uploadVideo(selected.file, exercise, {
        onProgress: setProgress,
        signal: controller.signal,
        durationS: selected.durationS ?? undefined,
      });
      router.push(`/patient?seance=${encodeURIComponent(video.id)}&sent=1`);
    } catch (e) {
      setError(uploadErrorMessage(e));
      setUploading(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="space-y-8">
      <UploadSteps current={uploading ? 1 : 0} />
      {noProgram && (
        <p className="rounded-2xl bg-rose-wash p-4 text-sm text-rose-deep">
          Votre kinésithérapeute ne vous a pas encore prescrit d&apos;exercice : l&apos;envoi d&apos;une vidéo
          n&apos;est pas encore possible.
        </p>
      )}
      <ExercisePicker value={exercise} onChange={setChoice} disabled={uploading || noProgram} allowed={allowed} />
      <div>
        <p className="stretch-mid mb-3 text-lg font-[680]">2. Avant de filmer</p>
        <FramingTips exercise={exercise} />
      </div>
      <VideoPicker selected={selected} onSelect={onSelect} disabled={uploading} />

      <section aria-labelledby="consent-title" className="space-y-2">
        <h2 id="consent-title" className="stretch-mid text-lg font-[680]">
          4. Consentement
        </h2>
        <label className="flex cursor-pointer gap-3 rounded-2xl bg-surface p-4 ring-1 ring-line has-checked:ring-2 has-checked:ring-tape has-focus-visible:outline-3 has-focus-visible:outline-tape">
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            disabled={uploading}
            className="mt-0.5 size-5 shrink-0 accent-brand"
          />
          <span className="text-sm">
            J&apos;accepte l&apos;envoi de cette vidéo. C&apos;est une donnée de santé : elle sert uniquement à analyser
            mon exercice et n&apos;est visible que par moi et mon kinésithérapeute. L&apos;analyse compare mon geste au
            geste attendu ; elle ne pose aucun diagnostic.
          </span>
        </label>
      </section>

      {error && (
        <p
          role="alert"
          className="flex items-start gap-2 rounded-2xl bg-rose-wash p-4 text-sm font-[600] text-rose-deep"
        >
          <Icon name="alert" className="mt-0.5 shrink-0" />
          {error}
        </p>
      )}

      {uploading ? (
        <div className="space-y-4 rounded-[1.75rem] bg-surface p-6 ring-1 ring-line" aria-live="polite">
          <p className="truncate text-sm text-ink-soft">{selected?.file.name}</p>
          <ProgressBar value={progress} label={progress < 1 ? "Envoi en cours…" : "Enregistrement…"} />
          <button
            type="button"
            onClick={() => abort.current?.abort()}
            className={buttonClass("ghost", "w-full sm:w-auto")}
          >
            Annuler l&apos;envoi
          </button>
        </div>
      ) : (
        <div className="space-y-2">
          <button
            type="submit"
            disabled={missing.length > 0}
            aria-describedby={missing.length > 0 ? "upload-missing" : undefined}
            className={buttonClass("primary", "min-h-12 w-full text-base sm:w-auto sm:px-8")}
          >
            <Icon name="upload" />
            Envoyer la vidéo
          </button>
          {missing.length > 0 && (
            <p id="upload-missing" className="text-sm text-ink-soft">
              Pour envoyer : {missing.join(", ")}.
            </p>
          )}
        </div>
      )}
    </form>
  );
}
