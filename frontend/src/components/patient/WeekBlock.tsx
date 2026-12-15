"use client";

import Link from "next/link";
import { describeItem } from "@/lib/program";
import { weekProgress } from "@/lib/sessions";
import { EXERCISE_LABEL } from "@/lib/labels";
import type { Exercise, Program, VideoOut } from "@/types/contracts";
import { buttonClass } from "../ui/button";
import { Icon } from "../ui/Icon";
import { TapeProgress } from "../ui/TapeProgress";

/**
 * « Cette semaine » : pour l'exercice de la séance affichée (sinon le premier du programme), vidéos envoyées depuis
 * lundi (heure locale) comparées à `frequency_per_week` (calcul : lib/sessions.ts, weekProgress), rappel du
 * programme et liens vers l'envoi et le programme.
 */
export function WeekBlock({
  program,
  videos,
  exercise,
}: Readonly<{ program: Program | null; videos: readonly VideoOut[]; exercise?: Exercise }>) {
  const item = program?.items.find((i) => i.exercise === exercise) ?? program?.items[0];
  if (!item) return null;
  const { done, target, reached } = weekProgress(videos, item, new Date());
  const left = Math.max(0, target - done);

  return (
    <section aria-labelledby="week-title">
      <h2 id="week-title" className="stretch-mid text-lg font-[680]">
        Cette semaine
      </h2>
      <p className="tnum mt-3 text-sm text-ink-soft">
        {done} séance{done > 1 ? "s" : ""} sur {target}
        {reached ? ", objectif atteint." : `, encore ${left} à faire.`}
      </p>
      <div className="mt-4">
        <TapeProgress value={done} max={target} label={`${done} séances envoyées sur ${target} cette semaine`} />
      </div>
      <p className="mt-6 text-base">
        {EXERCISE_LABEL[item.exercise]} : {describeItem(item)}.
      </p>
      {item.instructions && <p className="mt-1 text-sm text-ink-soft">{item.instructions}</p>}
      <div className="mt-6 flex flex-wrap gap-2">
        <Link href={`/patient/upload?exercise=${item.exercise}`} className={buttonClass("primary")}>
          <Icon name="upload" />
          Envoyer une vidéo
        </Link>
        <Link href="/patient/programme" className={buttonClass("ghost")}>
          Voir le programme
        </Link>
      </div>
    </section>
  );
}
