"use client";

import { useEffect, useState } from "react";
import { LoadingState } from "@/components/ui/LoadingState";
import { StatusBadge } from "@/components/video/StatusBadge";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { EXERCISE_LABEL } from "@/lib/labels";
import { loadErrorMessage, sortByMostRecent } from "@/lib/results";
import type { VideoOut } from "@/types/contracts";

// Espace kiné (M5) : vidéos des patients. Détail, patients, commentaires, programmes : Sprint 2
// (réutilisera VideoList et VideoDetailView de l'espace patient).
export default function KinePage() {
  const [videos, setVideos] = useState<VideoOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listVideos()
      .then((list) => setVideos(sortByMostRecent(list)))
      .catch((e: unknown) => setError(loadErrorMessage(e)));
  }, []);

  return (
    <section className="space-y-6">
      <h1 className="text-2xl font-bold text-brand-dark">Vidéos de mes patients</h1>
      {error && (
        <p role="alert" className="text-sm text-warn-dark">
          {error}
        </p>
      )}
      {!videos && !error && <LoadingState />}
      {videos && (
        <ul className="divide-y divide-slate-200 rounded-lg border border-slate-200">
          {videos.map((v) => (
            <li key={v.id} className="flex items-center justify-between gap-3 px-4 py-3">
              <span className="min-w-0">
                <span className="block font-medium">{EXERCISE_LABEL[v.exercise]}</span>
                <span className="block text-sm text-slate-600">{formatDateTime(v.uploaded_at)}</span>
              </span>
              <StatusBadge status={v.status} />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
