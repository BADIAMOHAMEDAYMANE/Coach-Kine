"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { SessionPicker } from "@/components/patient/SessionPicker";
import { WeekBlock } from "@/components/patient/WeekBlock";
import { buttonClass } from "@/components/ui/button";
import { ErrorMessage } from "@/components/ui/ErrorMessage";
import { Icon } from "@/components/ui/Icon";
import { Skeleton } from "@/components/ui/Skeleton";
import { VideoDetailView } from "@/components/video/VideoDetailView";
import { api } from "@/lib/api";
import { loadMyProgram } from "@/lib/my-program";
import { needsPolling, sortByMostRecent } from "@/lib/results";
import { usePolledData } from "@/lib/usePolledData";
import { useVideoDetails } from "@/lib/video-details";

const loadVideos = () => api.listVideos().then(sortByMostRecent);
const never = () => false;

function Loading() {
  return (
    <div className="space-y-6" aria-busy="true">
      <span className="sr-only">Chargement de vos séances…</span>
      <div className="flex gap-2">
        <Skeleton className="h-14 w-48" />
        <Skeleton className="h-14 w-40" />
      </div>
      <Skeleton className="h-12 w-2/3" />
      <Skeleton className="h-64 w-full" />
    </div>
  );
}

function Empty() {
  return (
    <div className="mx-auto max-w-xl py-16 text-center">
      <h1 className="stretch text-2xl font-[740]">Votre première séance vous attend</h1>
      <p className="mt-3 text-ink-soft">
        Filmez-vous pendant un exercice de votre programme : chaque répétition sera analysée et vous verrez quoi
        corriger.
      </p>
      <Link href="/patient/upload" className={buttonClass("primary", "mt-6")}>
        <Icon name="camera" />
        Filmer ma séance
      </Link>
    </div>
  );
}

/**
 * Espace patient · Mes séances : sélecteur des vidéos (plus récentes d'abord, rafraîchies tant qu'une analyse est
 * en cours), puis la séance choisie (`?seance=<id>`, sinon la dernière) avec chronophotographie, mot du kiné et
 * « Cette semaine ».
 */
function Sessions() {
  const params = useSearchParams();
  const router = useRouter();
  const { data: videos, error, reload } = usePolledData(loadVideos, needsPolling);
  const { data: program } = usePolledData(loadMyProgram, never);
  const details = useVideoDetails(videos ?? []);

  if (!videos) return error ? <ErrorMessage message={error} onRetry={reload} /> : <Loading />;
  if (videos.length === 0) return <Empty />;

  const sent = params.get("sent");
  const wanted = params.get("seance");
  // Séance demandée absente de la liste (autre patient, identifiant inconnu) : rien n'est révélé, la dernière s'affiche
  const missing = wanted !== null && !videos.some((v) => v.id === wanted);
  const current = videos.find((v) => v.id === wanted) ?? videos[0];
  const pick = (id: string) => router.replace(`/patient?seance=${encodeURIComponent(id)}`, { scroll: false });

  return (
    <div className="mx-auto max-w-[76rem]">
      {sent && (
        <output className="mb-6 flex items-center gap-2 rounded-2xl bg-tape-wash p-4 text-sm font-[600] text-tape-deep">
          <Icon name="check" />
          Vidéo envoyée. L&apos;analyse démarre : son statut se met à jour tout seul.
        </output>
      )}
      {missing && (
        <p role="alert" className="mb-6 rounded-2xl bg-rose-wash p-4 text-sm text-rose-deep">
          Cette vidéo est introuvable, ou vous n&apos;y avez pas accès. Voici votre dernière séance.
        </p>
      )}
      {error && <ErrorMessage message={error} onRetry={reload} />}
      <SessionPicker videos={videos} details={details} currentId={current.id} onPick={pick} />
      <VideoDetailView
        key={current.id}
        id={current.id}
        uploadHref={`/patient/upload?exercise=${current.exercise}`}
        aside={<WeekBlock program={program?.program ?? null} videos={videos} exercise={current.exercise} />}
      />
    </div>
  );
}

export default function PatientPage() {
  return (
    <Suspense>
      <Sessions />
    </Suspense>
  );
}
