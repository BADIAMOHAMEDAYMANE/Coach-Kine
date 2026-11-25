"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { MyProgram } from "@/components/patient/MyProgram";
import { LoadingState } from "@/components/ui/LoadingState";
import { VideoList } from "@/components/video/VideoList";
import { api } from "@/lib/api";
import { needsPolling, sortByMostRecent } from "@/lib/results";
import { usePolledData } from "@/lib/usePolledData";
import type { VideoOut } from "@/types/contracts";

const loadVideos = () => api.listVideos().then(sortByMostRecent);
const detailHref = (video: VideoOut) => `/patient/videos/${video.id}`;

function UploadLink() {
  return (
    <Link
      href="/patient/upload"
      className="inline-flex min-h-12 items-center justify-center rounded-lg bg-brand px-4 font-semibold text-white hover:bg-brand-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
    >
      Envoyer une vidéo
    </Link>
  );
}

// Espace patient : mon programme (M5.10), puis mes vidéos, de la plus récente à la plus ancienne, rafraîchies tant
// qu'une analyse est en cours.
function PatientVideos() {
  const sent = useSearchParams().get("sent");
  const { data: videos, error, polling, reload } = usePolledData(loadVideos, needsPolling);

  return (
    <section className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-brand-dark">Mes vidéos</h1>
        <UploadLink />
      </div>

      {sent && (
        <output className="block rounded-md bg-green-50 p-3 text-sm font-medium text-green-900">
          Vidéo envoyée. L&apos;analyse va démarrer : son statut se met à jour tout seul ci-dessous.
        </output>
      )}

      <MyProgram />

      {error && (
        <div role="alert" className="flex flex-wrap items-center gap-3 rounded-md bg-orange-50 p-3 text-sm text-warn-dark">
          <span>{error}</span>
          <button type="button" onClick={reload} className="min-h-11 rounded-md border border-warn px-3 font-medium">
            Réessayer
          </button>
        </div>
      )}

      {!videos && !error && <LoadingState label="Chargement de vos vidéos…" />}

      {videos?.length === 0 && (
        <div className="rounded-lg border border-dashed border-slate-300 p-6 text-center">
          <p className="mb-4">Vous n&apos;avez pas encore envoyé de vidéo.</p>
          <UploadLink />
        </div>
      )}

      {videos && videos.length > 0 && (
        <>
          <VideoList videos={videos} hrefFor={detailHref} highlight={sent} />
          {polling && (
            <p className="text-sm text-slate-600" aria-live="polite">
              Une analyse est en cours : la liste se met à jour toutes les 5 secondes.
            </p>
          )}
        </>
      )}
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
