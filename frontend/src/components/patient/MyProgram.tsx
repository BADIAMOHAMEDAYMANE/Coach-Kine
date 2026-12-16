"use client";

import Link from "next/link";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { EXERCISE_FRAMING, FRAMING_TIPS } from "@/lib/framing";
import { EXERCISE_LABEL } from "@/lib/labels";
import { loadMyProgram } from "@/lib/my-program";
import { DEFAULT_ANGLE, REST_ANGLE } from "@/lib/pose";
import { describeItem } from "@/lib/program";
import { sortByMostRecent } from "@/lib/results";
import { weekProgress } from "@/lib/sessions";
import { usePolledData } from "@/lib/usePolledData";
import { useReplay } from "@/lib/useReplay";
import type { Exercise, ProgramItem, VideoOut } from "@/types/contracts";
import { buttonClass } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Icon } from "../ui/Icon";
import { Skeleton } from "../ui/Skeleton";
import { TapeProgress } from "../ui/TapeProgress";
import { PoseFigure } from "../video/PoseFigure";

const never = () => false;
const loadVideos = () => api.listVideos().then(sortByMostRecent);

/** Geste attendu, en silhouette schématique animée (position typique de l'exercice, pas un objectif chiffré). */
function MovementDemo({ exercise }: Readonly<{ exercise: Exercise }>) {
  const { angle, playing, play, stop, reduced } = useReplay(DEFAULT_ANGLE[exercise], REST_ANGLE[exercise]);
  return (
    <div className="flex flex-col rounded-[1.75rem] bg-night p-6 text-white md:self-start">
      <p className="text-sm text-white/75">Le geste attendu (schéma)</p>
      <PoseFigure
        exercise={exercise}
        angle={angle}
        tone="night"
        className="mx-auto my-4 h-56 w-40"
        label={`Silhouette schématique : ${EXERCISE_LABEL[exercise]}`}
      />
      <button
        type="button"
        onClick={playing ? stop : play}
        className="inline-flex min-h-11 items-center gap-2 self-start rounded-full bg-white pr-5 pl-3 text-sm font-[600] text-night hover:bg-tape-wash"
      >
        <Icon name={playing ? "pause" : "play"} />
        {playing ? "Arrêter" : "Voir le mouvement"}
      </button>
      {reduced && <p className="mt-3 text-xs text-white/75">Animation désactivée (mouvement réduit).</p>}
    </div>
  );
}

function ProgramEntry({ item, videos }: Readonly<{ item: ProgramItem; videos: readonly VideoOut[] | null }>) {
  const week = videos ? weekProgress(videos, item, new Date()) : null;
  return (
    <section aria-labelledby={`program-${item.exercise}`} className="grid gap-10 md:grid-cols-[18rem_1fr]">
      <MovementDemo exercise={item.exercise} />
      <div>
        <h2 id={`program-${item.exercise}`} className="stretch text-2xl font-[760]">
          {EXERCISE_LABEL[item.exercise]}
        </h2>
        <dl className="mt-5 divide-y divide-line border-y border-line">
          <div className="grid gap-1 py-4 sm:grid-cols-[12rem_1fr] sm:gap-6">
            <dt className="text-sm text-ink-soft">Séries et fréquence</dt>
            <dd className="text-base">{describeItem(item)}</dd>
          </div>
          <div className="grid gap-1 py-4 sm:grid-cols-[12rem_1fr] sm:gap-6">
            <dt className="text-sm text-ink-soft">Consignes de votre kiné</dt>
            <dd className="text-base">{item.instructions || "Aucune consigne particulière."}</dd>
          </div>
          <div className="grid gap-1 py-4 sm:grid-cols-[12rem_1fr] sm:gap-6">
            <dt className="text-sm text-ink-soft">Pour bien filmer</dt>
            <dd className="text-base">{EXERCISE_FRAMING[item.exercise]}</dd>
          </div>
        </dl>
        {week && (
          <div className="mt-8">
            <h3 className="stretch-mid text-lg font-[680]">Cette semaine</h3>
            <p className="tnum mt-2 text-sm text-ink-soft">
              {week.done} séance{week.done > 1 ? "s" : ""} envoyée{week.done > 1 ? "s" : ""} sur {week.target}
              {week.reached ? ", objectif atteint." : "."}
            </p>
            <div className="mt-3 max-w-md">
              <TapeProgress
                value={week.done}
                max={week.target}
                label={`${week.done} séances sur ${week.target} cette semaine`}
              />
            </div>
          </div>
        )}
        <Link href={`/patient/upload?exercise=${item.exercise}`} className={buttonClass("primary", "mt-8")}>
          <Icon name="camera" />
          Filmer cet exercice
        </Link>
      </div>
    </section>
  );
}

/** Page « Mon programme » (GET /me/program, lecture seule) : un bloc par exercice prescrit, puis les conseils de cadrage. */
export function MyProgram() {
  const { data, error, reload } = usePolledData(loadMyProgram, never);
  const { data: videos } = usePolledData(loadVideos, never);
  const program = data?.program ?? null;

  return (
    <div className="mx-auto max-w-5xl space-y-12">
      <header>
        <h1 className="stretch text-2xl font-[760] sm:text-3xl">Mon programme</h1>
        {program && (
          <p className="mt-2 text-sm text-ink-soft">
            Mis à jour le <time dateTime={program.updated_at}>{formatDateTime(program.updated_at)}</time>
          </p>
        )}
      </header>

      {error && !data && <ErrorMessage message={error} onRetry={reload} />}
      {!data && !error && (
        <div aria-busy="true">
          <span className="sr-only">Chargement de votre programme…</span>
          <Skeleton className="h-96 w-full" />
        </div>
      )}
      {data && (!program || program.items.length === 0) && (
        <p className="max-w-xl text-ink-soft">
          Votre kinésithérapeute n&apos;a pas encore prescrit d&apos;exercice. Il vous préparera un programme après
          votre prochain rendez-vous.
        </p>
      )}
      {program?.items.map((item, index) => (
        <ProgramEntry key={`${item.exercise}-${index}`} item={item} videos={videos} />
      ))}

      <section aria-labelledby="framing-title" className="rounded-[1.75rem] bg-surface p-6 ring-1 ring-line">
        <h2 id="framing-title" className="stretch-mid text-lg font-[680]">
          Pour une analyse fiable
        </h2>
        <ul className="mt-3 max-w-[64ch] list-disc space-y-2 pl-5 text-ink-soft">
          {FRAMING_TIPS.map((tip) => (
            <li key={tip}>{tip}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
