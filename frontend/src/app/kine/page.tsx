"use client";

import { PatientVideosPanel } from "@/components/kine/PatientVideosPanel";
import { useKineData } from "@/components/kine/KineDataProvider";
import { ErrorMessage } from "@/components/ui/ErrorMessage";
import { Skeleton } from "@/components/ui/Skeleton";
import { defaultPatientId, summarizePatients } from "@/lib/kine";

// Espace kiné (M5.9) : vue d'ensemble. Ordinateur : aperçu du patient qui a des nouvelles vidéos (sinon le premier).
// Téléphone : la liste des patients s'affiche sous cette vue d'ensemble (KineShell).
export default function KinePage() {
  const { patients, videos, seen } = useKineData();
  const summaries = patients.data && videos.data ? summarizePatients(patients.data, videos.data, seen) : null;
  const preview = summaries ? defaultPatientId(summaries) : null;
  const fresh = summaries?.reduce((n, s) => n + s.newIds.size, 0) ?? 0;
  const running = summaries?.reduce((n, s) => n + s.running, 0) ?? 0;

  const tiles = summaries && [
    { label: summaries.length > 1 ? "patients" : "patient", value: summaries.length },
    { label: fresh > 1 ? "vidéos analysées à consulter" : "vidéo analysée à consulter", value: fresh },
    { label: running > 1 ? "analyses en cours" : "analyse en cours", value: running },
  ];

  return (
    <div className="space-y-6">
      <section aria-labelledby="overview-title" className="space-y-3">
        <h1 id="overview-title" className="text-2xl font-bold text-brand-dark">
          Mes patients
        </h1>
        {tiles ? (
          <dl className="grid grid-cols-3 gap-2 sm:gap-3">
            {tiles.map((tile) => (
              <div key={tile.label} className="flex flex-col-reverse justify-end rounded-lg bg-brand-mint p-3">
                <dt className="text-xs text-slate-700 sm:text-sm">{tile.label}</dt>
                <dd className="text-2xl font-bold text-brand-dark sm:text-3xl">{tile.value}</dd>
              </div>
            ))}
          </dl>
        ) : (
          !patients.error && !videos.error && <Skeleton className="h-20 w-full" />
        )}
        {videos.error && <ErrorMessage message={videos.error} onRetry={videos.reload} />}
      </section>

      {preview && (
        <div className="hidden md:block">
          <PatientVideosPanel key={preview} patientId={preview} mode="preview" />
        </div>
      )}
    </div>
  );
}
