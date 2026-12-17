"use client";

import { formatSeconds } from "@/lib/format";
import { REST_ANGLE } from "@/lib/pose";
import { feedbackForRepetition, KEY_ANGLE_LABEL } from "@/lib/results";
import { amplitude, ANGLE_SCALE, shortLabel } from "@/lib/sessions";
import { useReplay } from "@/lib/useReplay";
import type { Exercise, Feedback, Repetition } from "@/types/contracts";
import { buttonClass } from "../ui/button";
import { Icon } from "../ui/Icon";
import { PoseFigure } from "./PoseFigure";

/** Jauge neutre de l'angle clé : repos → geste le plus ample, sans objectif (aucun seuil dans les contrats). */
function AngleGauge({ exercise, angle }: Readonly<{ exercise: Exercise; angle: number }>) {
  const scale = ANGLE_SCALE[exercise];
  const position = amplitude(exercise, angle) ?? 0;
  return (
    <div>
      <div className="relative h-3 rounded-full bg-line-soft" aria-hidden="true">
        <div
          className="tape absolute inset-y-0 left-0 bg-ink-soft"
          style={{ width: `${Math.max(3, position * 100)}%` }}
        />
      </div>
      <div className="tnum mt-2 flex justify-between gap-3 text-xs text-ink-soft">
        <span>{scale.restLabel}</span>
        <span className="text-right">{scale.fullLabel}</span>
      </div>
    </div>
  );
}

/**
 * Détail d'une répétition : « Revoir le geste » (vraie vidéo annotée au début de la répétition si elle existe,
 * sinon silhouette schématique animée), verdict, message et conseil du `feedback` (C5, traduits par le backend),
 * angle clé, répétitions précédente et suivante.
 */
export function RepDetail({
  exercise,
  rep,
  total,
  feedback,
  onSeek,
  onPrev,
  onNext,
}: Readonly<{
  exercise: Exercise;
  rep: Repetition;
  total: number;
  feedback: readonly Feedback[];
  /** Fourni quand la vidéo annotée est lisible : aller à `start_s` dans la vraie vidéo. */
  onSeek?: (seconds: number) => void;
  onPrev?: () => void;
  onNext?: () => void;
}>) {
  const ok = rep.label === "correct";
  const peak = rep.key_angle_deg ?? null;
  const replay = useReplay(peak ?? REST_ANGLE[exercise], REST_ANGLE[exercise]);
  const messages = ok ? [] : feedbackForRepetition(rep, feedback);
  const [first, ...others] = messages;
  const moment = `${formatSeconds(rep.start_s)} à ${formatSeconds(rep.end_s)} dans la vidéo`;

  let replayButton = (
    <button
      type="button"
      onClick={replay.playing ? replay.stop : replay.play}
      className="grid size-11 shrink-0 place-items-center rounded-full bg-white text-night hover:bg-tape-wash"
      aria-label={replay.playing ? "Arrêter l'animation" : `Rejouer la répétition ${rep.index} (animation schématique)`}
    >
      <Icon name={replay.playing ? "pause" : "play"} />
    </button>
  );
  if (onSeek) {
    replayButton = (
      <button
        type="button"
        onClick={() => onSeek(rep.start_s)}
        className="grid size-11 shrink-0 place-items-center rounded-full bg-white text-night hover:bg-tape-wash"
        aria-label={`Voir la répétition ${rep.index} dans la vidéo annotée`}
      >
        <Icon name="play" />
      </button>
    );
  }

  return (
    <section
      aria-labelledby="rep-title"
      className="grid overflow-hidden rounded-[1.75rem] bg-surface ring-1 ring-line md:grid-cols-[minmax(15rem,20rem)_1fr]"
    >
      <div className="flex flex-col bg-night p-5 text-white">
        <div className="flex items-center justify-between text-xs text-white/75">
          <span>Revoir le geste</span>
          {peak !== null && <span className="tnum">{Math.round(replay.angle)}°</span>}
        </div>
        <PoseFigure
          exercise={exercise}
          angle={replay.angle}
          errors={rep.errors}
          tone="night"
          className="mx-auto my-3 h-52 w-36"
          label={`Silhouette schématique de la répétition ${rep.index}`}
        />
        <div className="mt-auto flex items-center gap-3">
          {replayButton}
          <p className="text-xs text-white/75">
            {replay.reduced && !onSeek ? "Animation désactivée (mouvement réduit)." : moment}
          </p>
        </div>
      </div>

      <div className="flex flex-col gap-5 p-6 sm:p-8">
        <div className="flex flex-wrap items-center gap-3">
          <p className="tnum text-sm text-ink-soft">
            Répétition {rep.index} sur {total}
          </p>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-[600] ${
              ok ? "bg-tape-wash text-tape-deep" : "bg-rose-wash text-rose-deep"
            }`}
          >
            <Icon name={ok ? "check" : "alert"} width={14} height={14} strokeWidth={2.2} />
            {ok ? "Correcte" : "À corriger"}
          </span>
        </div>

        <div>
          <h2 id="rep-title" className="stretch-mid max-w-[30ch] text-xl font-[680] text-ink">
            {first ? `${shortLabel(first.message_fr)}.` : "Mouvement bien exécuté."}
          </h2>
          {first && <p className="mt-3 max-w-[52ch] text-base text-ink-soft">{first.advice_fr}</p>}
          {others.length > 0 && (
            <ul className="mt-4 space-y-3 border-t border-line pt-4">
              {others.map((f) => (
                <li key={f.code} className="text-sm">
                  <span className="font-[620] text-rose-deep">{shortLabel(f.message_fr)}.</span>{" "}
                  <span className="text-ink-soft">{f.advice_fr}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        {peak !== null && (
          <div className="max-w-md">
            <p className="mb-3 text-sm">
              <span className="text-ink-soft">{KEY_ANGLE_LABEL[exercise]} : </span>
              <span className="tnum font-[650]">{Math.round(peak)}°</span>
            </p>
            <AngleGauge exercise={exercise} angle={peak} />
          </div>
        )}

        <div className="mt-auto flex gap-2 pt-2">
          <button type="button" className={buttonClass("quiet")} onClick={onPrev} disabled={!onPrev}>
            <Icon name="prev" />
            Précédente
          </button>
          <button type="button" className={buttonClass("quiet")} onClick={onNext} disabled={!onNext}>
            Suivante
            <Icon name="next" />
          </button>
        </div>
      </div>
    </section>
  );
}
