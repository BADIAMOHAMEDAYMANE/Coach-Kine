"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { EXERCISE_LABEL, STATUS_LABEL } from "@/lib/labels";
import type { VideoOut } from "@/types/contracts";

// Espace patient (M5) : liste des vidéos ; détail du résultat et rafraîchissement automatique : M5.7.
function PatientVideos() {
  const sent = useSearchParams().get("sent");
  const [videos, setVideos] = useState<VideoOut[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listVideos()
      .then(setVideos)
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Impossible de charger vos données"));
  }, []);

  return (
    <section className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-brand-dark">Mes vidéos</h1>
        <Link
          href="/patient/upload"
          className="inline-flex min-h-12 items-center rounded-lg bg-brand px-4 font-semibold text-white hover:bg-brand-dark"
        >
          Envoyer une vidéo
        </Link>
      </div>
      {sent && (
        <p role="status" className="rounded-md bg-green-50 p-3 text-sm font-medium text-green-900">
          Vidéo envoyée. L&apos;analyse va démarrer : le résultat apparaîtra ici.
        </p>
      )}
      {error && (
        <p role="alert" className="text-sm text-warn-dark">
          {error}
        </p>
      )}
      <ul className="divide-y rounded border">
        {videos.map((v) => (
          <li key={v.id} className="flex justify-between px-4 py-2">
            <span>{EXERCISE_LABEL[v.exercise]}</span>
            <span className="text-slate-600">{STATUS_LABEL[v.status]}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function PatientPage() {
  return (
    <Suspense>
      <PatientVideos />
    </Suspense>
  );
}
