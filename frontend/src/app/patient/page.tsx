"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { EXERCISE_LABEL, STATUS_LABEL } from "@/lib/labels";
import { useSession } from "@/lib/useSession";
import type { VideoDetail, VideoOut } from "@/types/contracts";

// Espace patient (M5) : liste des vidéos et résultat de l'analyse. Upload, programme : Sprint 1–2.
export default function PatientPage() {
  const session = useSession("patient");
  const [videos, setVideos] = useState<VideoOut[]>([]);
  const [detail, setDetail] = useState<VideoDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!session) return;
    api
      .listVideos()
      .then(async (list) => {
        setVideos(list);
        const done = list.find((v) => v.status === "done");
        if (done) setDetail(await api.getVideo(done.id));
      })
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Impossible de charger vos données"));
  }, [session]);

  if (!session) return null;
  return (
    <section className="space-y-6">
      <h1 className="text-2xl font-bold text-brand-dark">Mes vidéos</h1>
      {error && <p className="text-sm text-warn">{error}</p>}
      <ul className="divide-y rounded border">
        {videos.map((v) => (
          <li key={v.id} className="flex justify-between px-4 py-2">
            <span>{EXERCISE_LABEL[v.exercise]}</span>
            <span className="text-slate-500">{STATUS_LABEL[v.status]}</span>
          </li>
        ))}
      </ul>
      {detail?.analysis && (
        <div className="rounded bg-brand-mint p-4">
          <h2 className="mb-2 font-semibold">
            {detail.analysis.correct} répétitions correctes sur {detail.analysis.repetitions}
          </h2>
          <ul className="space-y-1 text-sm">
            {detail.feedback?.map((f) => (
              <li key={`${f.rep_index}-${f.code}`}>
                Répétition {f.rep_index} : {f.message_fr} {f.advice_fr}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
