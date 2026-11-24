"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { defaultPatientId, secondaryLine, summarizePatients } from "@/lib/kine";
import { Avatar } from "../ui/Avatar";
import { ErrorMessage } from "../ui/ErrorMessage";
import { SkeletonList } from "../ui/Skeleton";
import { useKineData } from "./KineDataProvider";

/**
 * Colonne « Mes patients (N) » : un élément par patient (initiales, nom, dernière vidéo), pastille orange avec le
 * nombre de nouvelles vidéos analysées. Patient ouvert surligné ; sur /kine, le patient montré en aperçu
 * (ordinateur seulement) est surligné lui aussi.
 */
export function PatientSidebar() {
  const { patients, videos, seen } = useKineData();
  const pathname = usePathname();
  const opened = /^\/kine\/patients\/([^/]+)/.exec(pathname)?.[1] ?? null;

  if (patients.error) return <ErrorMessage message={patients.error} onRetry={patients.reload} />;

  const summaries = patients.data ? summarizePatients(patients.data, videos.data ?? [], seen) : null;
  const preview = pathname === "/kine" && summaries ? defaultPatientId(summaries) : null;

  return (
    <nav aria-labelledby="patients-title" className="rounded-lg border border-slate-200 p-3">
      <h2 id="patients-title" className="mb-2 px-1 font-semibold">
        Mes patients{summaries && ` (${summaries.length})`}
      </h2>
      {!summaries && <SkeletonList rows={2} label="Chargement de vos patients…" />}
      {summaries?.length === 0 && <p className="px-1 text-sm text-slate-600">Aucun patient ne vous est encore rattaché.</p>}
      {summaries && summaries.length > 0 && (
        <ul className="space-y-1">
          {summaries.map((summary) => {
            const { patient } = summary;
            const isOpened = patient.id === opened;
            const isPreview = patient.id === preview;
            const fresh = videos.data ? summary.newIds.size : 0;
            let highlight = "hover:bg-slate-50";
            if (isOpened) highlight = "bg-brand-mint";
            else if (isPreview) highlight = "hover:bg-slate-50 md:bg-brand-mint";
            return (
              <li key={patient.id}>
                <Link
                  href={`/kine/patients/${patient.id}`}
                  aria-current={isOpened ? "page" : undefined}
                  className={`flex min-h-16 items-center gap-3 rounded-md px-2 py-2 focus-visible:outline-2 focus-visible:outline-brand ${highlight}`}
                >
                  <Avatar name={patient.full_name} />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium">{patient.full_name}</span>
                    <span className="block truncate text-sm text-slate-600">
                      {videos.data ? secondaryLine(summary) : patient.email}
                    </span>
                  </span>
                  {fresh > 0 && (
                    <span className="shrink-0 rounded-full bg-warn-dark px-2 py-0.5 text-xs font-bold text-white">
                      {fresh}
                      <span className="sr-only"> {fresh > 1 ? "nouvelles vidéos" : "nouvelle vidéo"}</span>
                    </span>
                  )}
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </nav>
  );
}
