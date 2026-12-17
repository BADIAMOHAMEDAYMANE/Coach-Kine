"use client";

import { type KeyboardEvent, useRef } from "react";
import { KEY_ANGLE_LABEL } from "@/lib/results";
import { amplitude, errorLabel } from "@/lib/sessions";
import type { Exercise, Feedback, Repetition } from "@/types/contracts";
import { PoseFigure } from "./PoseFigure";

const pct = (t: number, duration: number) => `${Math.min(100, Math.max(0, (t / duration) * 100))}%`;

/**
 * Chronophotographie d'une séance : une silhouette schématique par répétition, posée à son instant réel (milieu de
 * `start_s` → `end_s`), au-dessus d'une bande par répétition (bleu correcte, rose à corriger) et d'un point à la
 * hauteur de `key_angle_deg` (échelle neutre). Pas de courbe continue : C4 ne donne qu'un angle par répétition.
 * Choix d'une répétition à la souris, au toucher ou au clavier (flèches, Début, Fin).
 */
export function SessionTimeline({
  exercise,
  reps,
  durationS,
  feedback,
  selected,
  onSelect,
}: Readonly<{
  exercise: Exercise;
  reps: readonly Repetition[];
  durationS: number;
  feedback: readonly Feedback[];
  selected: number;
  onSelect: (index: number) => void;
}>) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const duration = Math.max(durationS, reps.at(-1)?.end_s ?? 0, 1);
  const step = duration > 30 ? 10 : 5;
  const ticks = Array.from({ length: Math.floor(duration / step) + 1 }, (_, i) => i * step);

  const onKey = (event: KeyboardEvent) => {
    const position = reps.findIndex((r) => r.index === selected);
    let next = position;
    if (event.key === "ArrowRight" || event.key === "ArrowDown") next = Math.min(reps.length - 1, position + 1);
    else if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = Math.max(0, position - 1);
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = reps.length - 1;
    else return;
    event.preventDefault();
    onSelect(reps[next].index);
    refs.current[next]?.focus();
  };

  const name = (r: Repetition) =>
    r.label === "correct"
      ? "correcte"
      : `à corriger : ${(r.errors ?? []).map((c) => errorLabel(c, feedback)).join(", ")}`;

  return (
    <div className="-mx-4 overflow-x-auto px-4 pb-2 sm:mx-0 sm:px-0">
      <div className="relative" style={{ minWidth: `max(100%, ${reps.length * 4.75}rem)` }}>
        <div
          role="radiogroup"
          aria-label="Répétitions de la séance (silhouettes schématiques)"
          onKeyDown={onKey}
          className="relative h-[8.5rem]"
        >
          {reps.map((r, i) => {
            const active = r.index === selected;
            const ok = r.label === "correct";
            let tile = "hover:bg-surface";
            if (active) tile = ok ? "-translate-y-1 bg-tape-wash" : "-translate-y-1 bg-rose-wash";
            let badge = ok ? "text-tape-deep" : "text-rose-deep";
            if (active) badge = ok ? "bg-tape-deep text-white" : "bg-rose-deep text-white";
            return (
              <button
                key={r.index}
                ref={(el) => {
                  refs.current[i] = el;
                }}
                type="button"
                role="radio"
                aria-checked={active}
                tabIndex={active ? 0 : -1}
                aria-label={`Répétition ${r.index}, ${name(r)}`}
                onClick={() => onSelect(r.index)}
                style={{ left: pct((r.start_s + r.end_s) / 2, duration) }}
                className={`absolute bottom-0 flex w-[4.25rem] -translate-x-1/2 flex-col items-center rounded-2xl pt-1 pb-1.5 transition-[background-color,transform] duration-200 ${tile}`}
              >
                <PoseFigure
                  exercise={exercise}
                  angle={r.key_angle_deg}
                  errors={r.errors}
                  tone={ok ? "ok" : "fix"}
                  className="h-[5.5rem] w-16"
                />
                <span
                  className={`tnum mt-0.5 grid h-6 min-w-6 place-items-center rounded-full px-1.5 text-xs font-[700] ${badge}`}
                >
                  {r.index}
                  <span className="sr-only">{ok ? " (correcte)" : " (à corriger)"}</span>
                </span>
              </button>
            );
          })}
        </div>

        {/* Bandes par répétition et point à la hauteur de l'angle clé (décoratifs : les silhouettes ci-dessus portent le sens) */}
        <div aria-hidden="true" className="relative mt-2 h-24 rounded-xl bg-surface/60">
          {reps.map((r) => {
            const active = r.index === selected;
            const ok = r.label === "correct";
            const height = amplitude(exercise, r.key_angle_deg);
            return (
              <span
                key={r.index}
                style={{ left: pct(r.start_s, duration), width: pct(r.end_s - r.start_s, duration) }}
                className="absolute inset-y-0"
              >
                <span
                  className={`absolute inset-0 rounded-md ${ok ? "bg-tape" : "bg-rose"} ${active ? "opacity-25" : "opacity-10"}`}
                />
                {height !== null && (
                  <span
                    className={`absolute left-1/2 size-2.5 -translate-x-1/2 translate-y-1/2 rounded-full ${ok ? "bg-tape-deep" : "bg-rose-deep"}`}
                    style={{ bottom: `${8 + height * 80}%` }}
                  />
                )}
              </span>
            );
          })}
        </div>
        <div aria-hidden="true" className="tnum relative mt-1 h-5 text-xs text-ink-faint">
          {ticks.map((t, i) => {
            let align = "-translate-x-1/2";
            if (i === 0) align = "";
            else if (t > duration - step / 2) align = "-translate-x-full";
            return (
              <span key={t} className={`absolute whitespace-nowrap ${align}`} style={{ left: pct(t, duration) }}>
                {t} s
              </span>
            );
          })}
        </div>
      </div>
      <p className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-1 text-xs text-ink-soft">
        <span className="flex items-center gap-2">
          <span aria-hidden="true" className="h-2.5 w-5 rounded bg-tape/30" /> correcte
        </span>
        <span className="flex items-center gap-2">
          <span aria-hidden="true" className="h-2.5 w-5 rounded bg-rose/30" /> à corriger
        </span>
        <span className="flex items-center gap-2">
          <span aria-hidden="true" className="size-2.5 rounded-full bg-ink-soft" />{" "}
          {KEY_ANGLE_LABEL[exercise].toLowerCase()} (plus haut = geste plus ample)
        </span>
        <span>Silhouettes schématiques, pas la pose réelle.</span>
      </p>
    </div>
  );
}
