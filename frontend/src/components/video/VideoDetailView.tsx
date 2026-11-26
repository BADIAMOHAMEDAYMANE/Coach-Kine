"use client";

import Link from "next/link";
import { useCallback, useRef, useState } from "react";
import { api } from "@/lib/api";
import { mergeComments } from "@/lib/comments";
import { formatDateTime, formatDuration } from "@/lib/format";
import { EXERCISE_LABEL } from "@/lib/labels";
import { isRunning, POLL_INTERVAL_MS, summarize, summaryText, videoLoadErrorMessage } from "@/lib/results";
import { usePolledData } from "@/lib/usePolledData";
import type { CommentOut, VideoDetail } from "@/types/contracts";
import { ErrorMessage } from "../ui/ErrorMessage";
import { LoadingState } from "../ui/LoadingState";
import { AnalysisStats } from "./AnalysisStats";
import { AnnotatedVideo } from "./AnnotatedVideo";
import { CommentForm } from "./CommentForm";
import { CommentList, type CommentViewer } from "./CommentList";
import { ErrorSummary } from "./ErrorSummary";
import { FailureNotice } from "./FailureNotice";
import { RepDots } from "./RepDots";
import { RepetitionList } from "./RepetitionList";
import { StatusBadge } from "./StatusBadge";

/** Qui lit la page : les textes s'adressent au patient (« votre vidéo ») ou au kiné (« la vidéo »). */
export type Audience = "patient" | "kine";

const stillRunning = (video: VideoDetail) => isRunning(video.status);

const TEXT = {
  patient: {
    pending: "Votre vidéo est en attente d'analyse.",
    processing: "Analyse en cours…",
    comments: "Commentaires de votre kinésithérapeute",
    model: "Elle compare votre geste au geste attendu et ne remplace pas l'avis de votre kinésithérapeute.",
  },
  kine: {
    pending: "La vidéo est en attente d'analyse.",
    processing: "Analyse en cours…",
    comments: "Commentaires",
    model: "Elle compare le geste au geste attendu ; elle ne pose aucun diagnostic.",
  },
} as const;

/**
 * Détail d'une vidéo (GET /videos/{id}) : cartes chiffrées, vidéo annotée, frise et liste des répétitions, erreurs
 * regroupées, échec expliqué, commentaires. Partagé par l'espace patient et l'espace kiné ; le kiné peut en plus
 * ajouter un commentaire (`canComment`), affiché aussitôt sans recharger la page.
 */
export function VideoDetailView({
  id,
  backHref,
  backLabel = "← Mes vidéos",
  uploadHref,
  audience = "patient",
  subtitle,
  canComment = false,
  viewer,
}: Readonly<{
  id: string;
  backHref: string;
  backLabel?: string;
  /** Lien « Refaire une vidéo » en cas d'échec (patient seulement). */
  uploadHref?: string;
  audience?: Audience;
  /** Ligne au-dessus du titre (ex. nom du patient, côté kiné). */
  subtitle?: string;
  /** Formulaire de commentaire (kiné). */
  canComment?: boolean;
  /** Utilisateur connecté : signe ses propres commentaires. */
  viewer?: CommentViewer;
}>) {
  const load = useCallback(() => api.getVideo(id), [id]);
  const { data: video, error, reload } = usePolledData(load, stillRunning, POLL_INTERVAL_MS, videoLoadErrorMessage);
  const player = useRef<HTMLVideoElement>(null);
  const [playable, setPlayable] = useState(false);
  // Commentaires ajoutés depuis l'ouverture : affichés sans attendre un rechargement (fusionnés sans doublon).
  const [added, setAdded] = useState<CommentOut[]>([]);
  const onCommentCreated = useCallback((comment: CommentOut) => setAdded((list) => [...list, comment]), []);
  const text = TEXT[audience];

  const seek = useCallback((seconds: number) => {
    const element = player.current;
    if (!element) return;
    element.currentTime = seconds;
    const reduceMotion = globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    element.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
    element.play().catch(() => undefined); // lecture automatique refusée : le moment est quand même sélectionné
  }, []);

  const back = (
    <Link href={backHref} className="inline-flex min-h-11 items-center text-brand-dark underline underline-offset-4">
      {backLabel}
    </Link>
  );

  if (!video) {
    return (
      <section className="space-y-4">
        {back}
        {error ? <ErrorMessage message={error} onRetry={reload} /> : <LoadingState label="Chargement du résultat…" />}
      </section>
    );
  }

  const analysis = video.analysis;
  const done = video.status === "done" && analysis?.status === "done";
  const failure = analysis?.status === "failed" ? analysis.failure : null;
  const reps = analysis?.reps ?? [];
  const feedback = video.feedback ?? [];

  return (
    <article className="space-y-6">
      {back}
      <header className="space-y-2">
        {subtitle && <p className="text-sm font-medium text-brand">{subtitle}</p>}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-2xl font-bold text-brand-dark">{EXERCISE_LABEL[video.exercise]}</h1>
          <StatusBadge status={video.status} />
        </div>
        <p className="text-sm text-slate-600">
          Envoyée le {formatDateTime(video.uploaded_at)}
          {video.duration_s != null && <> · {formatDuration(video.duration_s)}</>}
        </p>
      </header>

      {error && <ErrorMessage message={error} />}

      {isRunning(video.status) && (
        <output className="block rounded-lg bg-sky-50 p-4 text-sky-900">
          {text[video.status]} Cette page se met à jour toute seule.
        </output>
      )}

      {failure && <FailureNotice failure={failure} uploadHref={uploadHref} audience={audience} />}

      {video.status === "done" && !analysis && (
        <p className="rounded-lg bg-slate-100 p-4">Le résultat de cette analyse n&apos;est pas disponible.</p>
      )}

      {done && analysis && (
        <>
          <section aria-labelledby="summary-title" className="space-y-3">
            <h2 id="summary-title" className="text-lg font-semibold text-brand-dark">
              {summaryText(summarize(analysis))}
            </h2>
            <AnalysisStats analysis={analysis} />
            <RepDots reps={reps} />
          </section>

          <section aria-labelledby="annotated-title" className="space-y-2">
            <h2 id="annotated-title" className="text-lg font-semibold">
              Vidéo annotée
            </h2>
            <AnnotatedVideo key={video.annotated_video_url ?? "none"} url={video.annotated_video_url} ref={player} onAvailable={setPlayable} />
          </section>

          <section aria-labelledby="errors-title" className="space-y-3">
            <h2 id="errors-title" className="text-lg font-semibold">
              À corriger
            </h2>
            <ErrorSummary reps={reps} feedback={feedback} />
          </section>

          <section aria-labelledby="reps-title" className="space-y-3">
            <h2 id="reps-title" className="text-lg font-semibold">
              Répétition par répétition
            </h2>
            <RepetitionList exercise={analysis.exercise} reps={reps} feedback={feedback} onSeek={playable ? seek : undefined} />
          </section>
        </>
      )}

      <section aria-labelledby="comments-title" className="space-y-3">
        <h2 id="comments-title" className="text-lg font-semibold">
          {text.comments}
        </h2>
        <CommentList comments={mergeComments(video.comments ?? [], added.filter((c) => c.video_id === video.id))} audience={audience} viewer={viewer} />
        {canComment && (
          <div className="rounded-lg border border-slate-200 p-4">
            <h3 className="mb-2 font-semibold">Ajouter un commentaire</h3>
            <CommentForm videoId={video.id} onCreated={onCommentCreated} running={isRunning(video.status)} />
          </div>
        )}
      </section>

      {analysis?.model_version && (
        <p className="text-xs text-slate-500">
          Analyse automatique : modèle {analysis.model_version}. {text.model}
        </p>
      )}
    </article>
  );
}
