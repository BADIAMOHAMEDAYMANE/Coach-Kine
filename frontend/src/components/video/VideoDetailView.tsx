"use client";

import Link from "next/link";
import { useCallback, useRef, useState } from "react";
import { api } from "@/lib/api";
import { formatDateTime, formatDuration } from "@/lib/format";
import { EXERCISE_LABEL } from "@/lib/labels";
import { isRunning, summarize, summaryText } from "@/lib/results";
import { usePolledData } from "@/lib/usePolledData";
import type { VideoDetail } from "@/types/contracts";
import { LoadingState } from "../ui/LoadingState";
import { AnnotatedVideo } from "./AnnotatedVideo";
import { CommentList } from "./CommentList";
import { FailureNotice } from "./FailureNotice";
import { RepetitionList } from "./RepetitionList";
import { StatusBadge } from "./StatusBadge";

const stillRunning = (video: VideoDetail) => isRunning(video.status);

const RUNNING_TEXT = {
  pending: "Votre vidéo est en attente d'analyse.",
  processing: "Analyse en cours…",
} as const;

/** Détail d'une vidéo (GET /videos/{id}) : résumé, vidéo annotée, répétitions, échec, commentaires du kiné. */
export function VideoDetailView({ id, backHref, uploadHref }: Readonly<{ id: string; backHref: string; uploadHref?: string }>) {
  const load = useCallback(() => api.getVideo(id), [id]);
  const { data: video, error, reload } = usePolledData(load, stillRunning);
  const player = useRef<HTMLVideoElement>(null);
  const [playable, setPlayable] = useState(false);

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
      ← Mes vidéos
    </Link>
  );

  if (!video) {
    return (
      <section className="space-y-4">
        {back}
        {error ? (
          <div role="alert" className="flex flex-wrap items-center gap-3 rounded-md bg-orange-50 p-3 text-sm text-warn-dark">
            <span>{error}</span>
            <button type="button" onClick={reload} className="min-h-11 rounded-md border border-warn px-3 font-medium">
              Réessayer
            </button>
          </div>
        ) : (
          <LoadingState label="Chargement du résultat…" />
        )}
      </section>
    );
  }

  const analysis = video.analysis;
  const done = video.status === "done" && analysis?.status === "done";
  const failure = analysis?.status === "failed" ? analysis.failure : null;

  return (
    <article className="space-y-6">
      {back}
      <header className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-2xl font-bold text-brand-dark">{EXERCISE_LABEL[video.exercise]}</h1>
          <StatusBadge status={video.status} />
        </div>
        <p className="text-sm text-slate-600">
          Envoyée le {formatDateTime(video.uploaded_at)}
          {video.duration_s != null && <> · {formatDuration(video.duration_s)}</>}
        </p>
      </header>

      {error && (
        <p role="alert" className="rounded-md bg-orange-50 p-3 text-sm text-warn-dark">
          {error}
        </p>
      )}

      {isRunning(video.status) && (
        <p role="status" className="rounded-lg bg-sky-50 p-4 text-sky-900">
          {RUNNING_TEXT[video.status]} Cette page se met à jour toute seule.
        </p>
      )}

      {failure && <FailureNotice failure={failure} uploadHref={uploadHref} />}

      {video.status === "done" && !analysis && (
        <p className="rounded-lg bg-slate-100 p-4">Le résultat de cette analyse n&apos;est pas disponible.</p>
      )}

      {done && analysis && (
        <>
          <section aria-labelledby="summary-title" className="rounded-lg bg-brand-mint p-4">
            <h2 id="summary-title" className="text-lg font-semibold text-brand-dark">
              {summaryText(summarize(analysis))}
            </h2>
          </section>

          <section aria-labelledby="annotated-title" className="space-y-2">
            <h2 id="annotated-title" className="text-lg font-semibold">
              Vidéo annotée
            </h2>
            <AnnotatedVideo key={video.annotated_video_url ?? "none"} url={video.annotated_video_url} ref={player} onAvailable={setPlayable} />
          </section>

          <section aria-labelledby="reps-title" className="space-y-3">
            <h2 id="reps-title" className="text-lg font-semibold">
              Répétition par répétition
            </h2>
            <RepetitionList
              exercise={analysis.exercise}
              reps={analysis.reps ?? []}
              feedback={video.feedback ?? []}
              onSeek={playable ? seek : undefined}
            />
          </section>
        </>
      )}

      <section aria-labelledby="comments-title" className="space-y-3">
        <h2 id="comments-title" className="text-lg font-semibold">
          Commentaires de votre kinésithérapeute
        </h2>
        <CommentList comments={video.comments ?? []} />
      </section>

      {analysis?.model_version && (
        <p className="text-xs text-slate-500">Analyse automatique : modèle {analysis.model_version}. Elle compare votre geste au geste attendu et ne remplace pas l&apos;avis de votre kinésithérapeute.</p>
      )}
    </article>
  );
}
