"use client";

import Link from "next/link";
import { type ReactNode, useCallback, useRef, useState } from "react";
import { api } from "@/lib/api";
import { mergeComments } from "@/lib/comments";
import { formatDayLong, formatDateTime, formatDuration } from "@/lib/format";
import { EXERCISE_LABEL } from "@/lib/labels";
import { isRunning, POLL_INTERVAL_MS, videoLoadErrorMessage } from "@/lib/results";
import { adviceChips, sessionSummary } from "@/lib/sessions";
import { usePolledData } from "@/lib/usePolledData";
import type { AnalysisResult, CommentOut, Feedback, VideoDetail } from "@/types/contracts";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Skeleton } from "../ui/Skeleton";
import { AnnotatedVideo } from "./AnnotatedVideo";
import { CommentForm } from "./CommentForm";
import { CommentList, type CommentViewer } from "./CommentList";
import { FailureNotice } from "./FailureNotice";
import { RepDetail } from "./RepDetail";
import { SessionTimeline } from "./SessionTimeline";
import { StatusBadge } from "./StatusBadge";

/** Qui lit la page : les textes s'adressent au patient (« votre vidéo ») ou au kiné (« la vidéo »). */
export type Audience = "patient" | "kine";

const stillRunning = (video: VideoDetail) => isRunning(video.status);

const TEXT = {
  patient: {
    pending: "Votre vidéo est en attente d'analyse.",
    processing: "Analyse en cours : le modèle repère chaque répétition et vérifie la posture.",
    comments: "Le mot de votre kiné",
    model: "Elle compare votre geste au geste attendu et ne remplace pas l'avis de votre kinésithérapeute.",
  },
  kine: {
    pending: "La vidéo est en attente d'analyse.",
    processing: "Analyse en cours…",
    comments: "Commentaires",
    model: "Elle compare le geste au geste attendu ; elle ne pose aucun diagnostic.",
  },
} as const;

/** Séance analysée : chronophotographie, détail de la répétition choisie et vidéo annotée si elle existe. */
function AnalysedSession({
  analysis,
  feedback,
  annotatedUrl,
}: Readonly<{ analysis: AnalysisResult; feedback: readonly Feedback[]; annotatedUrl: string | null | undefined }>) {
  const reps = analysis.reps ?? [];
  const [selected, setSelected] = useState(reps.find((r) => r.label === "incorrect")?.index ?? reps[0]?.index ?? 1);
  const player = useRef<HTMLVideoElement>(null);
  const [playable, setPlayable] = useState(false);
  const position = reps.findIndex((r) => r.index === selected);
  const rep = reps[position];

  const seek = useCallback((seconds: number) => {
    const element = player.current;
    if (!element) return;
    element.currentTime = seconds;
    const reduceMotion = globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    element.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
    element.play().catch(() => undefined); // lecture automatique refusée : le moment est quand même sélectionné
  }, []);

  if (reps.length === 0) {
    return (
      <p className="rounded-2xl bg-surface p-5 ring-1 ring-line">
        Aucune répétition n&apos;a été détectée dans cette vidéo.
      </p>
    );
  }

  return (
    <>
      <SessionTimeline
        exercise={analysis.exercise}
        reps={reps}
        durationS={analysis.duration_s}
        feedback={feedback}
        selected={selected}
        onSelect={setSelected}
      />
      {rep && (
        <RepDetail
          key={rep.index}
          exercise={analysis.exercise}
          rep={rep}
          total={reps.length}
          feedback={feedback}
          onSeek={playable ? seek : undefined}
          onPrev={position > 0 ? () => setSelected(reps[position - 1].index) : undefined}
          onNext={position < reps.length - 1 ? () => setSelected(reps[position + 1].index) : undefined}
        />
      )}
      {annotatedUrl && (
        <section aria-labelledby="annotated-title" className="space-y-3">
          <h2 id="annotated-title" className="stretch-mid text-lg font-[680]">
            Vidéo annotée
          </h2>
          <AnnotatedVideo key={annotatedUrl} url={annotatedUrl} ref={player} onAvailable={setPlayable} />
        </section>
      )}
    </>
  );
}

/**
 * Résultat d'une vidéo (GET /videos/{id}), partagé par l'espace patient et l'espace kiné : titre de la séance,
 * statuts en attente / en cours (rafraîchis toutes les 5 s), échec expliqué selon `failure.code`, chronophotographie
 * et détail par répétition, commentaires (le kiné peut en ajouter : `canComment`), mention du modèle.
 * `aside` : bloc affiché à côté des commentaires (ex. « Cette semaine » côté patient).
 */
export function VideoDetailView({
  id,
  backHref,
  backLabel = "← Mes séances",
  uploadHref,
  audience = "patient",
  subtitle,
  canComment = false,
  viewer,
  aside,
}: Readonly<{
  id: string;
  backHref?: string;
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
  aside?: ReactNode;
}>) {
  const load = useCallback(() => api.getVideo(id), [id]);
  const { data: video, error, reload } = usePolledData(load, stillRunning, POLL_INTERVAL_MS, videoLoadErrorMessage);
  // Commentaires ajoutés depuis l'ouverture : affichés sans attendre un rechargement (fusionnés sans doublon).
  const [added, setAdded] = useState<CommentOut[]>([]);
  const onCommentCreated = useCallback((comment: CommentOut) => setAdded((list) => [...list, comment]), []);
  const text = TEXT[audience];

  const back = backHref ? (
    <Link
      href={backHref}
      className="inline-flex min-h-11 items-center text-ink-soft underline underline-offset-4 hover:text-ink"
    >
      {backLabel}
    </Link>
  ) : null;

  if (!video) {
    return (
      <section className="space-y-4" aria-busy={!error}>
        {back}
        {error ? (
          <ErrorMessage message={error} onRetry={reload} />
        ) : (
          <>
            <span className="sr-only">Chargement du résultat…</span>
            <Skeleton className="h-12 w-2/3" />
            <Skeleton className="h-60 w-full" />
            <Skeleton className="h-72 w-full" />
          </>
        )}
      </section>
    );
  }

  const analysis = video.analysis;
  const done = video.status === "done" && analysis?.status === "done";
  const failure = analysis?.status === "failed" ? analysis.failure : null;
  const feedback = video.feedback ?? [];
  const comments = mergeComments(
    video.comments ?? [],
    added.filter((c) => c.video_id === video.id),
  );

  return (
    <article className="space-y-8">
      {back}
      <header className="max-w-3xl space-y-3">
        {subtitle && <p className="text-sm font-[600] text-tape-deep">{subtitle}</p>}
        <h1 className="stretch text-2xl font-[760] text-ink sm:text-3xl">
          {EXERCISE_LABEL[video.exercise]}, {formatDayLong(video.uploaded_at)}
        </h1>
        <div className="flex flex-wrap items-center gap-3">
          <StatusBadge status={video.status} />
          <p className="text-sm text-ink-soft">
            Envoyée le {formatDateTime(video.uploaded_at)}
            {video.duration_s != null && <> · {formatDuration(video.duration_s)}</>}
          </p>
        </div>
        {done && analysis && (
          <p className="max-w-[62ch] text-base text-ink-soft">
            {sessionSummary(analysis.correct, analysis.repetitions)}
            {analysis.repetitions > 0 && " Choisissez une silhouette pour revoir le geste et le conseil."}
          </p>
        )}
      </header>

      {error && <ErrorMessage message={error} />}

      {isRunning(video.status) && (
        <output className="flex items-center gap-3 rounded-2xl bg-tape-wash p-5 text-ink">
          <span
            aria-hidden="true"
            className="size-6 shrink-0 animate-spin rounded-full border-[3px] border-line border-t-tape motion-reduce:animate-none"
          />
          <span>{text[video.status]} Cette page se met à jour toute seule.</span>
        </output>
      )}

      {failure && <FailureNotice failure={failure} uploadHref={uploadHref} audience={audience} />}

      {video.status === "done" && !analysis && (
        <p className="rounded-2xl bg-surface p-5 ring-1 ring-line">
          Le résultat de cette analyse n&apos;est pas disponible.
        </p>
      )}

      {done && analysis && (
        <AnalysedSession
          key={video.id}
          analysis={analysis}
          feedback={feedback}
          annotatedUrl={video.annotated_video_url}
        />
      )}

      <div className={aside ? "grid gap-10 md:grid-cols-[1.3fr_1fr]" : ""}>
        <section aria-labelledby="comments-title" className="space-y-4">
          <h2 id="comments-title" className="stretch-mid text-lg font-[680]">
            {text.comments}
          </h2>
          <CommentList comments={comments} audience={audience} viewer={viewer} />
          {canComment && (
            <div className="rounded-2xl bg-surface p-5 ring-1 ring-line">
              <h3 className="mb-3 font-[650]">Ajouter un commentaire</h3>
              <CommentForm
                videoId={video.id}
                onCreated={onCommentCreated}
                running={isRunning(video.status)}
                suggestions={done && analysis ? adviceChips(analysis.reps ?? [], feedback) : []}
              />
            </div>
          )}
        </section>
        {aside}
      </div>

      {analysis?.model_version && (
        <p className="text-xs text-ink-soft">
          {analysis.duration_s > 0 && `Vidéo de ${formatDuration(analysis.duration_s)}, `}analysée par le modèle{" "}
          {analysis.model_version}. {text.model} Silhouettes schématiques, calculées à partir de l&apos;angle clé de
          chaque répétition.
        </p>
      )}
    </article>
  );
}
