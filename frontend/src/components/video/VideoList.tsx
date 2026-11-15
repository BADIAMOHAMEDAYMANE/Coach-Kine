import Link from "next/link";
import { formatDateTime, formatDuration } from "@/lib/format";
import { EXERCISE_LABEL } from "@/lib/labels";
import type { VideoOut } from "@/types/contracts";
import { StatusBadge } from "./StatusBadge";

/** Liste de vidéos (déjà triée) ; chaque ligne mène au détail. `highlight` : vidéo qui vient d'être envoyée. */
export function VideoList({
  videos,
  hrefFor,
  highlight,
}: Readonly<{ videos: readonly VideoOut[]; hrefFor: (video: VideoOut) => string; highlight?: string | null }>) {
  return (
    <ul className="divide-y divide-slate-200 overflow-hidden rounded-lg border border-slate-200">
      {videos.map((video) => (
        <li key={video.id} className={video.id === highlight ? "bg-green-50" : undefined}>
          <Link
            href={hrefFor(video)}
            className="flex min-h-16 items-center justify-between gap-3 px-4 py-3 hover:bg-slate-50 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-brand"
          >
            <span className="min-w-0">
              <span className="block font-medium">{EXERCISE_LABEL[video.exercise]}</span>
              <span className="block text-sm text-slate-600">
                {formatDateTime(video.uploaded_at)}
                {video.duration_s != null && <span className="whitespace-nowrap"> · {formatDuration(video.duration_s)}</span>}
              </span>
            </span>
            <StatusBadge status={video.status} />
          </Link>
        </li>
      ))}
    </ul>
  );
}
