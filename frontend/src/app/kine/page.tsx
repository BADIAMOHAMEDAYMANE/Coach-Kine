"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { EXERCISE_LABEL, STATUS_LABEL } from "@/lib/labels";
import { useSession } from "@/lib/useSession";
import type { VideoOut } from "@/types/contracts";

// Espace kiné (M5) : vidéos des patients. Patients, commentaires, programmes : Sprint 2.
export default function KinePage() {
  const session = useSession("kine");
  const [videos, setVideos] = useState<VideoOut[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (session) {
      api
        .listVideos(session.token)
        .then(setVideos)
        .catch((e: unknown) => setError(e instanceof Error ? e.message : "Impossible de charger les vidéos"));
    }
  }, [session]);

  if (!session) return null;
  return (
    <section className="space-y-6">
      <h1 className="text-2xl font-bold text-brand-dark">Vidéos de mes patients</h1>
      {error && <p className="text-sm text-warn">{error}</p>}
      <ul className="divide-y rounded border">
        {videos.map((v) => (
          <li key={v.id} className="flex justify-between px-4 py-2">
            <span>{EXERCISE_LABEL[v.exercise]}</span>
            <span className="text-slate-500">{STATUS_LABEL[v.status]}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
