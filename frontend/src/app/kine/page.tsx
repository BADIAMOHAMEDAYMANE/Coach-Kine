"use client";

import { useEffect, useState } from "react";
import { LoadingState } from "@/components/ui/LoadingState";
import { api } from "@/lib/api";
import { EXERCISE_LABEL, STATUS_LABEL } from "@/lib/labels";
import type { VideoOut } from "@/types/contracts";

// Espace kiné (M5) : vidéos des patients. Patients, commentaires, programmes : Sprint 2.
export default function KinePage() {
  const [videos, setVideos] = useState<VideoOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listVideos()
      .then(setVideos)
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Impossible de charger les vidéos"));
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
        <ul className="divide-y rounded border">
          {videos.map((v) => (
            <li key={v.id} className="flex justify-between px-4 py-2">
              <span>{EXERCISE_LABEL[v.exercise]}</span>
              <span className="text-slate-600">{STATUS_LABEL[v.status]}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
