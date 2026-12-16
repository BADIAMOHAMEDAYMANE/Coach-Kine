"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { defaultPatientId, secondaryLine, summarizePatients } from "@/lib/kine";
import { Avatar } from "../ui/Avatar";
import { ErrorMessage } from "../ui/ErrorMessage";
import { SkeletonList } from "../ui/Skeleton";
import { useKineData } from "./KineDataProvider";

/**
 * Colonne « Mes patients (N) » : un élément par patient (initiales, nom, dernière vidéo), pastille rose « N nouvelle(s) »
 * avec le nombre de nouvelles vidéos analysées. Patient ouvert surligné ; sur /kine, le patient montré en aperçu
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
    <nav aria-labelledby="patients-title" className="min-w-0 xl:sticky xl:top-10">
      <h2 id="patients-title" className="stretch-mid mb-4 px-1 text-lg font-[700]">
        Mes patients{summaries && <span className="tnum font-[500] text-ink-soft"> ({summaries.length})</span>}
      </h2>
      {!summaries && <SkeletonList rows={2} label="Chargement de vos patients…" />}
      {summaries?.length === 0 && (
        <p className="px-1 text-sm text-ink-soft">Aucun patient ne vous est encore rattaché.</p>
      )}
      {summaries && summaries.length > 0 && (
        <ul className="space-y-1.5">
          {summaries.map((summary) => {
            const { patient } = summary;
            const isOpened = patient.id === opened;
            const isPreview = patient.id === preview;
            const fresh = videos.data ? summary.newIds.size : 0;
            let highlight = "hover:bg-surface";
            if (isOpened) highlight = "bg-surface ring-2 ring-ink";
            else if (isPreview) highlight = "hover:bg-surface md:bg-surface md:ring-1 md:ring-line";
            return (
              <li key={patient.id}>
                <Link
                  href={`/kine/patients/${patient.id}`}
                  aria-current={isOpened ? "page" : undefined}
                  className={`flex min-h-16 items-center gap-3 rounded-2xl px-3 py-2.5 ${highlight}`}
                >
                  <Avatar name={patient.full_name} />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-[620]">{patient.full_name}</span>
                    <span className="block truncate text-xs text-ink-soft">
                      {videos.data ? secondaryLine(summary) : patient.email}
                    </span>
                  </span>
                  {fresh > 0 && (
                    <span className="tnum shrink-0 rounded-full bg-rose-deep px-2 py-0.5 text-[0.72rem] font-[700] text-white">
                      {fresh} {fresh > 1 ? "nouvelles" : "nouvelle"}
                      <span className="sr-only"> {fresh > 1 ? "vidéos analysées" : "vidéo analysée"}</span>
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
