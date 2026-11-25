"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { newVideoIds } from "@/lib/seen-videos";
import { patientSubtitle, videosOfPatient } from "@/lib/kine";
import { isFinal, isRunning } from "@/lib/results";
import { Avatar } from "../ui/Avatar";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Skeleton, SkeletonList } from "../ui/Skeleton";
import { KineVideoTable } from "./KineVideoTable";
import { useKineData } from "./KineDataProvider";
import { NotFound } from "./NotFound";
import { ProgramEditor } from "./ProgramEditor";
import { SessionCommentCard } from "./SessionCommentCard";

/**
 * Fiche d'un patient pour le kiné : nom, résumé et carte « Vidéos du patient ».
 * - `page` (/kine/patients/[id]) : les vidéos affichées sont ensuite marquées comme vues ;
 * - `preview` (/kine sur ordinateur) : aperçu du patient choisi automatiquement, rien n'est marqué.
 * En mode `page`, sous le tableau : commentaire d'une séance et programme du patient (M5.10).
 */
export function PatientVideosPanel({ patientId, mode }: Readonly<{ patientId: string; mode: "page" | "preview" }>) {
  const { patients, videos, seen, markSeen } = useKineData();
  // Vidéos déjà vues à l'ouverture de la fiche : celles qui n'y sont pas restent « nouvelles » pendant la visite.
  const [seenAtOpening] = useState(() => seen[patientId] ?? []);

  const patient = patients.data?.find((p) => p.id === patientId);
  const own = videos.data ? videosOfPatient(videos.data, patientId) : null;
  const finalIds = own?.filter((v) => isFinal(v.status)).map((v) => v.id) ?? [];
  const finalKey = finalIds.join(",");

  useEffect(() => {
    if (mode === "page" && patient && finalKey) markSeen(patientId, finalKey.split(","));
  }, [mode, patient, finalKey, patientId, markSeen]);

  if (patients.error) return <ErrorMessage message={patients.error} onRetry={patients.reload} />;
  if (!patients.data) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-56" />
        <SkeletonList rows={4} label="Chargement du patient…" />
      </div>
    );
  }
  if (!patient) return <NotFound title="Patient introuvable" text="Ce patient ne fait pas partie de vos patients." />;

  const newIds = own ? newVideoIds(own, seenAtOpening) : new Set<string>();
  const Heading = mode === "page" ? "h1" : "h2";

  return (
    <section className="space-y-5" aria-labelledby={`patient-${patient.id}`}>
      <header className="flex items-start gap-3">
        <Avatar name={patient.full_name} />
        <div className="min-w-0 flex-1">
          <Heading id={`patient-${patient.id}`} className="text-2xl font-bold text-brand-dark">
            {patient.full_name}
          </Heading>
          <p className="break-all text-sm text-slate-600">{patient.email}</p>
          {own && (
            <p className="mt-1 text-sm font-medium text-slate-700">
              {patientSubtitle({ videos: own, newIds, running: own.filter((v) => isRunning(v.status)).length })}
            </p>
          )}
          {patient.active === false && (
            <p className="mt-1 inline-block rounded-full bg-slate-200 px-2 py-0.5 text-xs font-medium text-slate-800">
              Compte désactivé
            </p>
          )}
        </div>
        {mode === "preview" && (
          <Link
            href={`/kine/patients/${patient.id}`}
            className="inline-flex min-h-11 shrink-0 items-center rounded-lg border border-brand px-3 text-sm font-medium text-brand-dark hover:bg-brand-mint"
          >
            Ouvrir la fiche
          </Link>
        )}
      </header>

      <section aria-labelledby={`videos-${patient.id}`} className="rounded-lg border border-slate-200 p-4">
        <h2 id={`videos-${patient.id}`} className="mb-3 text-lg font-semibold">
          Vidéos du patient
        </h2>
        {videos.error && <ErrorMessage message={videos.error} onRetry={videos.reload} />}
        {!own && !videos.error && <SkeletonList rows={3} label="Chargement des vidéos…" />}
        {own?.length === 0 && <p className="text-slate-600">Ce patient n&apos;a pas encore envoyé de vidéo.</p>}
        {own && own.length > 0 && <KineVideoTable patientId={patient.id} videos={own} newIds={newIds} />}
        {videos.polling && own?.some((v) => isRunning(v.status)) && (
          <p className="mt-3 text-sm text-slate-600" aria-live="polite">
            Une analyse est en cours : la liste se met à jour toutes les 5 secondes.
          </p>
        )}
      </section>

      {mode === "page" && own && own.length > 0 && <SessionCommentCard patientId={patient.id} videos={own} />}
      {mode === "page" && <ProgramEditor patientId={patient.id} />}
    </section>
  );
}
