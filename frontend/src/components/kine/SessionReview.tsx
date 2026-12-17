"use client";

import Link from "next/link";
import { type ReactNode, useCallback, useState } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { mergeComments } from "@/lib/comments";
import { formatDayLong, formatDuration, formatTime } from "@/lib/format";
import { KEY_ANGLE_LABEL } from "@/lib/results";
import { adviceChips, errorLabel } from "@/lib/sessions";
import type { DetailState } from "@/lib/video-details";
import type { CommentOut, VideoOut } from "@/types/contracts";
import { Skeleton } from "../ui/Skeleton";
import { CommentForm } from "../video/CommentForm";
import { CommentList } from "../video/CommentList";
import { FailureNotice } from "../video/FailureNotice";
import { SessionTimeline } from "../video/SessionTimeline";
import { StatusBadge } from "../video/StatusBadge";

/** Chronophotographie de la séance choisie dans le tableau, avec une ligne de lecture pour la répétition choisie. */
function Chronophotography({ detail }: Readonly<{ detail: DetailState | undefined }>) {
  const analysis = detail && detail !== "loading" && detail !== "error" ? detail.analysis : null;
  const reps = analysis?.reps ?? [];
  const [selected, setSelected] = useState(reps.find((r) => r.label === "incorrect")?.index ?? reps[0]?.index ?? 1);

  if (detail === undefined || detail === "loading") return <Skeleton className="h-56 w-full" />;
  if (detail === "error")
    return <p className="text-sm text-ink-soft">Le résultat de cette vidéo n&apos;a pas pu être chargé.</p>;
  if (!analysis)
    return <p className="text-sm text-ink-soft">Le résultat de cette analyse n&apos;est pas disponible.</p>;
  if (analysis.status === "failed" && analysis.failure)
    return <FailureNotice failure={analysis.failure} audience="kine" />;
  if (reps.length === 0) return <p className="text-sm text-ink-soft">Aucune répétition détectée dans cette vidéo.</p>;

  const rep = reps.find((r) => r.index === selected) ?? reps[0];
  const feedback = detail.feedback ?? [];
  return (
    <>
      <SessionTimeline
        exercise={analysis.exercise}
        reps={reps}
        durationS={analysis.duration_s}
        feedback={feedback}
        selected={rep.index}
        onSelect={setSelected}
      />
      <p className="mt-4 text-sm" aria-live="polite">
        <strong className="font-[700]">Répétition {rep.index}.</strong>{" "}
        {rep.label === "correct" ? "Correcte" : (rep.errors ?? []).map((c) => errorLabel(c, feedback)).join(" ; ")}
        {rep.key_angle_deg != null && (
          <>
            , {KEY_ANGLE_LABEL[analysis.exercise].toLowerCase()} :{" "}
            <span className="tnum">{Math.round(rep.key_angle_deg)}°</span>
          </>
        )}
        .
      </p>
    </>
  );
}

/**
 * Séance choisie dans le tableau du kiné : chronophotographie, puis « Commenter la séance » (commentaires existants,
 * formulaire, puces de conseils tirées du feedback C5), à côté de `aside` (matrice des erreurs) sur grand écran.
 * Les détails viennent du cache partagé avec le tableau.
 */
export function SessionReview({
  patientId,
  patientName,
  video,
  detail,
  aside,
}: Readonly<{
  patientId: string;
  patientName: string;
  video: VideoOut;
  detail: DetailState | undefined;
  aside?: ReactNode;
}>) {
  const { session } = useAuth();
  const viewer = session ? { id: session.user.id, name: session.user.full_name } : undefined;
  const [added, setAdded] = useState<CommentOut[]>([]);
  const onCreated = useCallback((comment: CommentOut) => setAdded((list) => [...list, comment]), []);
  const loaded = detail && detail !== "loading" && detail !== "error" ? detail : null;
  const comments = mergeComments(
    loaded?.comments ?? [],
    added.filter((c) => c.video_id === video.id),
  );
  const done = loaded?.analysis?.status === "done" ? loaded.analysis : null;
  const running = video.status === "pending" || video.status === "processing";

  return (
    <>
      <section aria-labelledby="session-title" className="rounded-[1.75rem] bg-surface p-5 ring-1 ring-line sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 id="session-title" className="stretch-mid text-lg font-[700]">
              Séance du {formatDayLong(video.uploaded_at)}
            </h2>
            <p className="mt-1 text-sm text-ink-soft">
              {video.duration_s != null ? `Vidéo de ${formatDuration(video.duration_s)} envoyée` : "Vidéo envoyée"} à{" "}
              {formatTime(video.uploaded_at)}.
              {done && done.repetitions > 0 && " Choisissez une répétition pour lire le détail."}
            </p>
          </div>
          <StatusBadge status={video.status} />
        </div>
        <div className="mt-6">
          {running ? (
            <p className="rounded-2xl bg-tape-wash p-4 text-sm">
              L&apos;analyse n&apos;est pas terminée : la liste se met à jour toute seule.
            </p>
          ) : (
            // Remonté quand le détail arrive : la répétition choisie par défaut est la première à corriger
            <Chronophotography
              key={`${video.id}-${typeof detail === "object" ? "prêt" : String(detail)}`}
              detail={detail}
            />
          )}
        </div>
        <Link
          href={`/kine/patients/${patientId}/videos/${video.id}`}
          className="mt-5 inline-flex min-h-11 items-center text-sm font-[600] text-tape-deep underline underline-offset-4"
        >
          Ouvrir le résultat complet
        </Link>
      </section>

      <div className="grid gap-10 lg:grid-cols-2">
        <section aria-labelledby="comment-title" className="min-w-0 space-y-4">
          <div>
            <h2 id="comment-title" className="stretch-mid text-lg font-[700]">
              Commenter la séance
            </h2>
            <p className="mt-1 text-sm text-ink-soft">Visible uniquement par {patientName} et vous.</p>
          </div>
          {comments.length > 0 && <CommentList comments={comments} audience="kine" viewer={viewer} />}
          <CommentForm
            key={video.id}
            videoId={video.id}
            onCreated={onCreated}
            running={running}
            suggestions={done ? adviceChips(done.reps ?? [], loaded?.feedback ?? []) : []}
          />
        </section>
        {aside}
      </div>
    </>
  );
}
