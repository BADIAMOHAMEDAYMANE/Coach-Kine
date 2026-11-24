"use client";

import Link from "next/link";
import { formatDate, formatDateTime } from "@/lib/format";
import { EXERCISE_LABEL } from "@/lib/labels";
import { FAILURE_SHORT, isRunning } from "@/lib/results";
import { type DetailState, useVideoDetails } from "@/lib/video-details";
import type { VideoOut } from "@/types/contracts";
import { Skeleton } from "../ui/Skeleton";
import { ErrorSummary } from "../video/ErrorSummary";
import { RepDots } from "../video/RepDots";
import { StatusBadge } from "../video/StatusBadge";

function NewTag() {
  return <span className="rounded-full bg-orange-100 px-2 py-0.5 text-xs font-semibold text-warn-dark">Nouvelle</span>;
}

/** Contenu des colonnes Répétitions, Résultat et Erreurs détectées, selon le statut et le détail chargé. */
function resultCells(video: VideoOut, detail: DetailState | undefined) {
  if (video.status === "pending" || video.status === "processing") {
    const waiting = <span className="text-sm text-slate-600">—</span>;
    return {
      reps: waiting,
      result: <span className="text-sm text-slate-600">Analyse à venir</span>,
      errors: waiting,
    };
  }
  if (detail === undefined || detail === "loading") {
    const loading = <Skeleton className="h-5 w-20" />;
    return { reps: loading, result: loading, errors: loading };
  }
  if (detail === "error" || !detail.analysis) {
    const missing = <span className="text-sm text-slate-600">Résultat indisponible</span>;
    return { reps: missing, result: null, errors: null };
  }
  const analysis = detail.analysis;
  if (analysis.status === "failed") {
    const reason = analysis.failure ? FAILURE_SHORT[analysis.failure.code] : FAILURE_SHORT.INTERNAL_ERROR;
    return {
      reps: <span className="text-sm text-slate-600">0</span>,
      result: <span className="text-sm">Non analysable</span>,
      errors: <span className="text-sm text-warn-dark">{reason}</span>,
    };
  }
  return {
    reps:
      analysis.repetitions > 0 ? <RepDots reps={analysis.reps ?? []} size="sm" /> : <span className="text-sm">0</span>,
    result: (
      <span className="whitespace-nowrap text-sm font-semibold">
        {analysis.correct} / {analysis.repetitions} correctes
      </span>
    ),
    errors: <ErrorSummary reps={analysis.reps ?? []} feedback={detail.feedback ?? []} compact />,
  };
}

/**
 * Vidéos d'un patient pour le kiné : tableau sur grand écran (Date · Exercice · Statut · Répétitions · Résultat ·
 * Erreurs détectées), cartes sur téléphone et tablette. Les résumés viennent de GET /videos/{id} (vidéos terminées seulement).
 */
export function KineVideoTable({
  patientId,
  videos,
  newIds,
}: Readonly<{
  patientId: string;
  videos: readonly VideoOut[];
  newIds: ReadonlySet<string>;
}>) {
  const details = useVideoDetails(videos);
  const href = (video: VideoOut) => `/kine/patients/${patientId}/videos/${video.id}`;

  return (
    <>
      {/* Tableau à partir de 1024 px ; en dessous, cartes. Le défilement éventuel reste dans la carte. */}
      <div className="hidden overflow-x-auto lg:block">
        <table className="w-full border-collapse text-left">
          <caption className="sr-only">Vidéos du patient, de la plus récente à la plus ancienne</caption>
          <thead>
            <tr className="border-b border-slate-200 text-sm text-slate-600">
              <th scope="col" className="py-2 pr-3 font-medium">
                Date
              </th>
              <th scope="col" className="py-2 pr-3 font-medium">
                Exercice
              </th>
              <th scope="col" className="py-2 pr-3 font-medium">
                Statut
              </th>
              <th scope="col" className="py-2 pr-3 font-medium">
                Répétitions
              </th>
              <th scope="col" className="py-2 pr-3 font-medium">
                Résultat
              </th>
              <th scope="col" className="py-2 font-medium">
                Erreurs détectées
              </th>
            </tr>
          </thead>
          <tbody>
            {videos.map((video) => {
              const cells = resultCells(video, details[video.id]);
              const fresh = newIds.has(video.id);
              return (
                <tr key={video.id} className={`border-b border-slate-100 align-top ${fresh ? "bg-orange-50/60" : ""}`}>
                  <td className="py-2 pr-3">
                    <Link
                      href={href(video)}
                      title={`Voir le résultat du ${formatDateTime(video.uploaded_at)}`}
                      className="inline-flex min-h-11 items-center whitespace-nowrap font-medium text-brand-dark underline underline-offset-4"
                    >
                      {formatDate(video.uploaded_at)}
                    </Link>
                    {fresh && (
                      <div>
                        <NewTag />
                      </div>
                    )}
                  </td>
                  <td className="py-4 pr-3">{EXERCISE_LABEL[video.exercise]}</td>
                  <td className="py-3.5 pr-3">
                    <StatusBadge status={video.status} />
                  </td>
                  <td className="py-3.5 pr-3">{cells.reps}</td>
                  <td className="py-4 pr-3">{cells.result}</td>
                  <td className="py-4">{cells.errors}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <ul className="space-y-3 lg:hidden">
        {videos.map((video) => {
          const cells = resultCells(video, details[video.id]);
          const running = isRunning(video.status); // en attente ou en cours : seul « Analyse à venir » est utile
          return (
            <li key={video.id}>
              <Link
                href={href(video)}
                className="block space-y-2 rounded-lg border border-slate-200 p-3 hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-brand"
              >
                <span className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium">
                    {EXERCISE_LABEL[video.exercise]}{" "}
                    <span className="font-normal text-slate-600">· {formatDate(video.uploaded_at)}</span>
                  </span>
                  <StatusBadge status={video.status} />
                </span>
                {newIds.has(video.id) && <NewTag />}
                <span className="flex flex-wrap items-center gap-3">
                  {!running && cells.reps}
                  {cells.result}
                </span>
                {!running && cells.errors && <span className="block">{cells.errors}</span>}
              </Link>
            </li>
          );
        })}
      </ul>
    </>
  );
}
