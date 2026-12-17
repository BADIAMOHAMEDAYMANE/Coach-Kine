"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { patientSubtitle, videosOfPatient } from "@/lib/kine";
import { isFinal, isRunning } from "@/lib/results";
import { newVideoIds } from "@/lib/seen-videos";
import { errorMatrix } from "@/lib/sessions";
import { useVideoDetails } from "@/lib/video-details";
import type { VideoDetail } from "@/types/contracts";
import { buttonClass } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Skeleton, SkeletonList } from "../ui/Skeleton";
import { ErrorMatrix } from "./ErrorMatrix";
import { KineVideoTable } from "./KineVideoTable";
import { useKineData } from "./KineDataProvider";
import { NotFound } from "./NotFound";
import { ProgramEditor } from "./ProgramEditor";
import { SessionReview } from "./SessionReview";

/**
 * Fiche d'un patient pour le kiné.
 * - `page` (/kine/patients/[id]) : tableau des vidéos (une ligne choisit la séance détaillée), chronophotographie et
 *   commentaire de la séance, erreurs au fil des séances, programme ; les vidéos terminées sont marquées comme vues ;
 * - `preview` (/kine sur ordinateur) : en-tête et tableau seulement, rien n'est marqué.
 */
export function PatientVideosPanel({ patientId, mode }: Readonly<{ patientId: string; mode: "page" | "preview" }>) {
  const { patients, videos, seen, markSeen } = useKineData();
  // Vidéos déjà vues à l'ouverture de la fiche : celles qui n'y sont pas restent « nouvelles » pendant la visite.
  const [seenAtOpening] = useState(() => seen[patientId] ?? []);
  const [chosenId, setChosenId] = useState<string | null>(null);

  const patient = patients.data?.find((p) => p.id === patientId);
  const own = videos.data ? videosOfPatient(videos.data, patientId) : null;
  const details = useVideoDetails(own ?? []);
  const finalKey = (own ?? [])
    .filter((v) => isFinal(v.status))
    .map((v) => v.id)
    .join(",");

  useEffect(() => {
    if (mode === "page" && patient && finalKey) markSeen(patientId, finalKey.split(","));
  }, [mode, patient, finalKey, patientId, markSeen]);

  if (patients.error) return <ErrorMessage message={patients.error} onRetry={patients.reload} />;
  if (!patients.data) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-12 w-64" />
        <SkeletonList rows={4} label="Chargement du patient…" />
      </div>
    );
  }
  if (!patient) return <NotFound title="Patient introuvable" text="Ce patient ne fait pas partie de vos patients." />;

  const newIds = own ? newVideoIds(own, seenAtOpening) : new Set<string>();
  const Heading = mode === "page" ? "h1" : "h2";
  // Séance détaillée : celle choisie dans le tableau, sinon la plus récente terminée, sinon la plus récente.
  const current = own?.find((v) => v.id === chosenId) ?? own?.find((v) => v.status === "done") ?? own?.[0];
  const loaded = Object.values(details).filter((d): d is VideoDetail => d !== "loading" && d !== "error");

  return (
    <section className="space-y-10" aria-labelledby={`patient-${patient.id}`}>
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <Heading id={`patient-${patient.id}`} className="stretch text-2xl font-[760] break-words sm:text-3xl">
            {patient.full_name}
          </Heading>
          <p className="mt-2 text-base text-ink-soft">
            <span className="break-all">{patient.email}</span>
            {own && (
              <> · {patientSubtitle({ videos: own, newIds, running: own.filter((v) => isRunning(v.status)).length })}</>
            )}
          </p>
          {patient.active === false && (
            <p className="mt-2 inline-block rounded-full bg-line-soft px-2.5 py-0.5 text-xs font-[600]">
              Compte désactivé
            </p>
          )}
        </div>
        {mode === "preview" && (
          <Link href={`/kine/patients/${patient.id}`} className={buttonClass("quiet")}>
            Ouvrir la fiche
          </Link>
        )}
      </header>

      <section aria-labelledby={`videos-${patient.id}`}>
        <h2 id={`videos-${patient.id}`} className="stretch-mid mb-3 text-lg font-[700]">
          Vidéos
        </h2>
        {videos.error && <ErrorMessage message={videos.error} onRetry={videos.reload} />}
        {!own && !videos.error && <SkeletonList rows={3} label="Chargement des vidéos…" />}
        {own?.length === 0 && (
          <p className="text-ink-soft">Aucune vidéo pour l&apos;instant. Elles apparaîtront ici dès leur envoi.</p>
        )}
        {own && own.length > 0 && (
          <KineVideoTable
            patientId={patient.id}
            videos={own}
            newIds={newIds}
            details={details}
            selectedId={mode === "page" ? current?.id : undefined}
            onSelect={mode === "page" ? setChosenId : undefined}
          />
        )}
        {videos.polling && own?.some((v) => isRunning(v.status)) && (
          <p className="mt-3 text-sm text-ink-soft" aria-live="polite">
            Une analyse est en cours : la liste se met à jour toutes les 5 secondes.
          </p>
        )}
      </section>

      {mode === "page" && current && (
        <SessionReview
          key={current.id}
          patientId={patient.id}
          patientName={patient.full_name}
          video={current}
          detail={details[current.id]}
          aside={
            <section aria-labelledby="trend-title" className="min-w-0">
              <h2 id="trend-title" className="stretch-mid text-lg font-[700]">
                Erreurs au fil des séances
              </h2>
              <p className="mt-1 mb-4 text-sm text-ink-soft">
                Nombre de répétitions concernées, sur les 5 dernières séances analysées.
              </p>
              <ErrorMatrix matrix={errorMatrix(loaded)} />
            </section>
          }
        />
      )}
      {mode === "page" && <ProgramEditor patientId={patient.id} />}
    </section>
  );
}
