"use client";

import { formatDate } from "@/lib/format";
import { EXERCISE_LABEL, STATUS_LABEL } from "@/lib/labels";
import type { DetailState } from "@/lib/video-details";
import type { VideoOut } from "@/types/contracts";
import { RepBarcode } from "../video/RepBarcode";

/** Deuxième ligne d'une séance : « 2 sur 3 correctes », ou son statut tant que l'analyse n'est pas finie. */
function caption(video: VideoOut, detail: DetailState | undefined): string {
  if (video.status !== "done") return STATUS_LABEL[video.status];
  if (detail && detail !== "loading" && detail !== "error" && detail.analysis) {
    return `${detail.analysis.correct} sur ${detail.analysis.repetitions} correctes`;
  }
  return STATUS_LABEL.done;
}

/**
 * Sélecteur de séances (vidéos du patient, plus récentes d'abord) : date, exercice, résultat et mini-histogramme
 * par répétition (détails chargés avec le cache et la limite de M5.9).
 */
export function SessionPicker({
  videos,
  details,
  currentId,
  onPick,
}: Readonly<{
  videos: readonly VideoOut[];
  details: Readonly<Record<string, DetailState>>;
  currentId: string;
  onPick: (id: string) => void;
}>) {
  return (
    <nav aria-label="Vos séances" className="-mx-4 mb-8 overflow-x-auto px-4 pb-1 sm:mx-0 sm:px-0">
      <ul className="flex gap-2">
        {videos.map((video, i) => {
          const active = video.id === currentId;
          const detail = details[video.id];
          const reps = detail && detail !== "loading" && detail !== "error" ? (detail.analysis?.reps ?? []) : [];
          return (
            <li key={video.id} className="shrink-0">
              <button
                type="button"
                onClick={() => onPick(video.id)}
                aria-current={active ? "true" : undefined}
                className={`flex min-h-14 items-center gap-3 rounded-2xl px-4 py-2.5 text-left transition-colors ${
                  active ? "bg-surface ring-2 ring-ink" : "ring-1 ring-line hover:bg-surface"
                }`}
              >
                <span>
                  <span className="block whitespace-nowrap text-sm font-[620]">
                    {i === 0 ? "Dernière séance" : formatDate(video.uploaded_at)}
                  </span>
                  <span className="tnum block whitespace-nowrap text-xs text-ink-soft">
                    {EXERCISE_LABEL[video.exercise]} · {caption(video, detail)}
                  </span>
                </span>
                {reps.length > 0 && <RepBarcode exercise={video.exercise} reps={reps} size="sm" />}
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
