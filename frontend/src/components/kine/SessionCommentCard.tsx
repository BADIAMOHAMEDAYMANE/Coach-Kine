"use client";

import Link from "next/link";
import { useId, useState } from "react";
import { formatDate } from "@/lib/format";
import { EXERCISE_LABEL, STATUS_LABEL } from "@/lib/labels";
import { isFinal, isRunning } from "@/lib/results";
import type { VideoOut } from "@/types/contracts";
import { CommentForm } from "../video/CommentForm";

/** Séance proposée par défaut : la plus récente dont l'analyse est terminée, sinon la plus récente. */
function defaultVideo(videos: readonly VideoOut[]): VideoOut | undefined {
  return videos.find((v) => isFinal(v.status)) ?? videos[0];
}

/**
 * Carte « Commenter la séance du … » sous le tableau de la fiche patient : choix de la séance (vidéo), puis le même
 * formulaire que la page du résultat. Les commentaires existants sont sur la page de chaque vidéo.
 * `videos` : vidéos du patient, plus récentes d'abord.
 */
export function SessionCommentCard({ patientId, videos }: Readonly<{ patientId: string; videos: readonly VideoOut[] }>) {
  const ids = useId();
  const [chosenId, setChosenId] = useState<string | null>(null);
  const video = videos.find((v) => v.id === chosenId) ?? defaultVideo(videos);
  if (!video) return null;
  const href = `/kine/patients/${patientId}/videos/${video.id}`;

  return (
    <section aria-labelledby={`${ids}-title`} className="rounded-lg border border-slate-200 p-4">
      <h2 id={`${ids}-title`} className="mb-3 text-lg font-semibold">
        Commenter la séance du {formatDate(video.uploaded_at)}
      </h2>
      <div className="mb-3 space-y-1">
        <label htmlFor={`${ids}-video`} className="block font-medium">
          Séance
        </label>
        <select
          id={`${ids}-video`}
          value={video.id}
          onChange={(e) => setChosenId(e.target.value)}
          className="block min-h-12 w-full rounded-lg border border-slate-300 bg-white px-3 text-base sm:w-auto"
        >
          {videos.map((v) => (
            <option key={v.id} value={v.id}>
              {formatDate(v.uploaded_at)} · {EXERCISE_LABEL[v.exercise]} · {STATUS_LABEL[v.status]}
            </option>
          ))}
        </select>
        <p className="text-sm">
          <Link href={href} className="inline-flex min-h-11 items-center text-brand-dark underline underline-offset-4">
            Voir le résultat et les commentaires de cette séance
          </Link>
        </p>
      </div>
      <CommentForm videoId={video.id} running={isRunning(video.status)} />
    </section>
  );
}
