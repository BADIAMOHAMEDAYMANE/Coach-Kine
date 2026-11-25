"use client";

import Link from "next/link";
import { api, ApiRequestError } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { EXERCISE_LABEL } from "@/lib/labels";
import { describeItem } from "@/lib/program";
import { usePolledData } from "@/lib/usePolledData";
import type { Program } from "@/types/contracts";
import { ErrorMessage } from "../ui/ErrorMessage";
import { SkeletonList } from "../ui/Skeleton";

const never = () => false;

/** GET /me/program ; NOT_FOUND = pas encore de programme (affiché comme tel, pas comme une erreur). */
const loadProgram = (): Promise<{ program: Program | null }> =>
  api.getMyProgram().then(
    (program) => ({ program }),
    (e: unknown) => {
      if (e instanceof ApiRequestError && e.status === 404) return { program: null };
      throw e;
    },
  );

/** Carte « Mon programme » de l'espace patient : exercices prescrits par le kiné (lecture seule). */
export function MyProgram() {
  const { data, error, reload } = usePolledData(loadProgram, never);

  return (
    <section aria-labelledby="program-title" className="rounded-lg border border-slate-200 p-4">
      <h2 id="program-title" className="text-lg font-semibold text-brand-dark">
        Mon programme
      </h2>
      {error && !data && <ErrorMessage message={error} onRetry={reload} />}
      {!data && !error && <ProgramLoading />}
      {data && <ProgramContent program={data.program} />}
    </section>
  );
}

function ProgramLoading() {
  return (
    <div className="mt-3">
      <SkeletonList rows={1} label="Chargement de votre programme…" />
    </div>
  );
}

function ProgramContent({ program }: Readonly<{ program: Program | null }>) {
  if (!program || program.items.length === 0) {
    return <p className="mt-2 text-sm text-slate-600">Votre kinésithérapeute n&apos;a pas encore prescrit d&apos;exercice.</p>;
  }
  return (
    <>
      <ul className="mt-3 space-y-3">
        {program.items.map((item, index) => (
          <li key={`${item.exercise}-${index}`} className="rounded-lg bg-brand-mint p-3">
            <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
              <p className="font-semibold">{EXERCISE_LABEL[item.exercise]}</p>
              <Link
                href={`/patient/upload?exercise=${item.exercise}`}
                className="inline-flex min-h-11 items-center text-sm text-brand-dark underline underline-offset-4"
              >
                Filmer cet exercice
              </Link>
            </div>
            <p>{describeItem(item)}</p>
            {item.instructions && <p className="mt-1 text-sm text-slate-700">Consignes : {item.instructions}</p>}
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-slate-600">
        Mis à jour le <time dateTime={program.updated_at}>{formatDateTime(program.updated_at)}</time>
      </p>
    </>
  );
}
