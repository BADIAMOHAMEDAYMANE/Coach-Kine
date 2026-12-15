"use client";

import Link from "next/link";
import { formatDate } from "@/lib/format";
import { EXERCISE_LABEL, STATUS_LABEL } from "@/lib/labels";
import { errorSummary, FAILURE_SHORT } from "@/lib/results";
import { shortLabel } from "@/lib/sessions";
import type { DetailState } from "@/lib/video-details";
import type { VideoOut } from "@/types/contracts";
import { Skeleton } from "../ui/Skeleton";
import { RepBarcode } from "../video/RepBarcode";

function NewTag() {
  return <span className="rounded-full bg-rose-deep px-2 py-0.5 text-[0.72rem] font-[700] text-white">Nouvelle</span>;
}

/** Résultat d'une vidéo : mini-histogramme et « x sur n », puces d'erreurs (feedback C5), ou statut / raison d'échec. */
function Result({ video, detail }: Readonly<{ video: VideoOut; detail: DetailState | undefined }>) {
  if (video.status === "pending" || video.status === "processing") {
    return <span className="text-sm text-ink-soft">{STATUS_LABEL[video.status]} : analyse à venir</span>;
  }
  if (detail === undefined || detail === "loading") return <Skeleton className="h-6 w-40" />;
  if (detail === "error" || !detail.analysis)
    return <span className="text-sm text-ink-soft">Résultat indisponible</span>;
  const analysis = detail.analysis;
  if (analysis.status === "failed") {
    const reason = analysis.failure ? FAILURE_SHORT[analysis.failure.code] : FAILURE_SHORT.INTERNAL_ERROR;
    return <span className="text-sm font-[560] text-rose-deep">Non analysable : {reason.toLowerCase()}</span>;
  }
  const errors = errorSummary(analysis.reps ?? [], detail.feedback ?? []);
  return (
    <span className="flex flex-wrap items-center gap-x-4 gap-y-2">
      <span className="flex items-center gap-3">
        {analysis.repetitions > 0 && <RepBarcode exercise={analysis.exercise} reps={analysis.reps ?? []} />}
        <span className="tnum text-sm whitespace-nowrap">
          <strong className="font-[700]">{analysis.correct}</strong>
          <span className="text-ink-soft"> sur {analysis.repetitions}</span>
        </span>
      </span>
      <span className="flex flex-wrap gap-1.5">
        {errors.length === 0 ? (
          <span className="text-sm text-tape-deep">Aucune erreur</span>
        ) : (
          errors.map((e) => (
            <span
              key={e.code}
              className="tnum rounded-full bg-rose-wash px-2.5 py-0.5 text-xs font-[560] text-rose-deep"
            >
              {shortLabel(e.label)}
              {e.count > 1 && ` ×${e.count}`}
            </span>
          ))
        )}
      </span>
    </span>
  );
}

/**
 * Vidéos d'un patient pour le kiné (plus récentes d'abord) : date, exercice, résultat. Sur la fiche, une ligne choisit
 * la séance détaillée plus bas (`onSelect`) ; dans l'aperçu de /kine, elle ouvre le résultat complet.
 */
export function KineVideoTable({
  patientId,
  videos,
  newIds,
  details,
  selectedId,
  onSelect,
}: Readonly<{
  patientId: string;
  videos: readonly VideoOut[];
  newIds: ReadonlySet<string>;
  details: Readonly<Record<string, DetailState>>;
  selectedId?: string;
  onSelect?: (id: string) => void;
}>) {
  return (
    <ul className="divide-y divide-line border-y border-line">
      {videos.map((video) => {
        const active = video.id === selectedId;
        const content = (
          <>
            <span className="flex items-start gap-2 sm:block">
              <span className={`block text-sm ${active ? "font-[700]" : "font-[560]"}`}>
                {formatDate(video.uploaded_at)}
              </span>
              <span className="block text-xs text-ink-soft">{EXERCISE_LABEL[video.exercise]}</span>
              {newIds.has(video.id) && (
                <span className="mt-1 inline-block sm:block">
                  <NewTag />
                </span>
              )}
            </span>
            <Result video={video} detail={details[video.id]} />
          </>
        );
        const rowClass = `grid w-full gap-3 px-3 py-4 text-left transition-colors sm:grid-cols-[8.5rem_1fr] sm:items-center sm:gap-6 ${
          active ? "bg-surface" : "hover:bg-surface/70"
        }`;
        return (
          <li key={video.id}>
            {onSelect ? (
              <button
                type="button"
                onClick={() => onSelect(video.id)}
                aria-current={active ? "true" : undefined}
                className={rowClass}
              >
                {content}
              </button>
            ) : (
              <Link href={`/kine/patients/${patientId}/videos/${video.id}`} className={rowClass}>
                {content}
              </Link>
            )}
          </li>
        );
      })}
    </ul>
  );
}
