// Calculs d'affichage de la refonte (séances, semaine, matrice des erreurs), à partir des seuls champs des contrats
// C2 et C4. Rien n'est inventé : pas de courbe d'angle, pas de seuil d'objectif (absents des contrats).
import type { Exercise, Feedback, ProgramItem, Repetition, VideoDetail, VideoOut } from "@/types/contracts";
import { errorSummary } from "./results";

/**
 * Échelle neutre de `key_angle_deg`, du repos vers le geste le plus ample, pour la jauge et les mini-histogrammes.
 * Bornes géométriques de l'articulation, pas un objectif : les contrats ne donnent aucun seuil par exercice.
 */
export const ANGLE_SCALE: Readonly<
  Record<Exercise, { rest: number; full: number; restLabel: string; fullLabel: string }>
> = {
  squat: { rest: 180, full: 60, restLabel: "Jambe tendue · 180°", fullLabel: "60° · très fléchie" },
  arm_abduction: { rest: 0, full: 180, restLabel: "Bras le long du corps · 0°", fullLabel: "180° · bras vertical" },
};

/** Position de l'angle sur l'échelle neutre, de 0 (repos) à 1 (geste le plus ample) ; null sans angle. */
export function amplitude(exercise: Exercise, angle: number | null | undefined): number | null {
  if (angle === null || angle === undefined) return null;
  const { rest, full } = ANGLE_SCALE[exercise];
  return Math.min(1, Math.max(0, (angle - rest) / (full - rest)));
}

/** « Le squat n'est pas assez profond. » → « Le squat n'est pas assez profond » (libellés courts, puces). */
export function shortLabel(message: string): string {
  return message.trim().replace(/[.!]$/, "");
}

/** Message (C5, via `feedback`) d'un code ; repli si le backend n'en a pas donné. */
export function errorLabel(code: string, feedback: readonly Feedback[]): string {
  const message = feedback.find((f) => f.code === code)?.message_fr;
  return message ? shortLabel(message) : `Erreur détectée (${code})`;
}

export interface AdviceChip {
  code: string;
  label: string;
  advice: string;
  reps: number[];
}

/**
 * Puces « + Conseil » du kiné : une par code d'erreur de la vidéo, avec le conseil `advice_fr` du feedback (C5) et
 * les numéros des répétitions concernées. Les codes sans feedback sont ignorés (aucun conseil inventé).
 */
export function adviceChips(
  reps: readonly Pick<Repetition, "index" | "errors">[],
  feedback: readonly Feedback[],
): AdviceChip[] {
  return errorSummary(reps, feedback).flatMap(({ code }) => {
    const entry = feedback.find((f) => f.code === code);
    if (!entry) return [];
    const indexes = reps.filter((r) => (r.errors ?? []).includes(code)).map((r) => r.index);
    return [{ code, label: shortLabel(entry.message_fr), advice: entry.advice_fr, reps: indexes }];
  });
}

/** Ligne ajoutée au commentaire par une puce : « Répétitions 2, 4 : <conseil> ». */
export function adviceLine(chip: AdviceChip): string {
  const which = chip.reps.length > 1 ? `Répétitions ${chip.reps.join(", ")}` : `Répétition ${chip.reps[0] ?? ""}`;
  return `${which.trim()} : ${chip.advice}`;
}

/** Début (lundi 0 h, heure locale) et fin (lundi suivant) de la semaine de `now`. */
export function weekBounds(now: Date): { start: Date; end: Date } {
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const shift = (start.getDay() + 6) % 7; // lundi = 0
  start.setDate(start.getDate() - shift);
  const end = new Date(start);
  end.setDate(end.getDate() + 7);
  return { start, end };
}

export interface WeekProgress {
  done: number;
  target: number;
  reached: boolean;
}

/**
 * « Cette semaine » : vidéos de l'exercice envoyées dans la semaine en cours (heure locale, lundi → dimanche, tous
 * statuts : la séance a été faite même si l'analyse a échoué), comparées à `frequency_per_week` du programme.
 */
export function weekProgress(
  videos: readonly Pick<VideoOut, "exercise" | "uploaded_at">[],
  item: ProgramItem,
  now: Date,
): WeekProgress {
  const { start, end } = weekBounds(now);
  const done = videos.filter((v) => {
    const t = Date.parse(v.uploaded_at);
    return v.exercise === item.exercise && t >= start.getTime() && t < end.getTime();
  }).length;
  return { done, target: item.frequency_per_week, reached: done >= item.frequency_per_week };
}

export interface ErrorMatrix {
  /** Codes présents, avec leur libellé (feedback), les plus fréquents d'abord. */
  rows: { code: string; label: string }[];
  /** Vidéos de la plus ancienne à la plus récente, avec le nombre de répétitions par code. */
  columns: { id: string; uploaded_at: string; counts: Record<string, number> }[];
}

/**
 * « Erreurs au fil des séances » : nombre de répétitions par code C5 sur les dernières vidéos terminées
 * (`analysis.reps[].errors`), au plus `limit` vidéos.
 */
export function errorMatrix(details: readonly VideoDetail[], limit = 5): ErrorMatrix {
  const done = [...details]
    .filter((d) => d.status === "done" && d.analysis?.status === "done")
    .sort((a, b) => Date.parse(a.uploaded_at) - Date.parse(b.uploaded_at))
    .slice(-limit);
  const totals = new Map<string, number>();
  const labels = new Map<string, string>();
  const columns = done.map((d) => {
    const counts: Record<string, number> = {};
    for (const rep of d.analysis?.reps ?? []) {
      for (const code of rep.errors ?? []) {
        counts[code] = (counts[code] ?? 0) + 1;
        totals.set(code, (totals.get(code) ?? 0) + 1);
        if (!labels.has(code)) labels.set(code, errorLabel(code, d.feedback ?? []));
      }
    }
    return { id: d.id, uploaded_at: d.uploaded_at, counts };
  });
  const rows = [...totals]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .map(([code]) => ({ code, label: labels.get(code) ?? code }));
  return { rows, columns };
}

/** Phrase sous le titre d'une séance : « 2 répétitions correctes sur 3, 1 à reprendre. » */
export function sessionSummary(correct: number, total: number): string {
  if (total === 0) return "Aucune répétition détectée dans cette vidéo.";
  const toFix = total - correct;
  if (toFix === 0) return `Les ${total} répétitions sont correctes. Continuez comme ça.`;
  const ok = `${correct} répétition${correct > 1 ? "s" : ""} correcte${correct > 1 ? "s" : ""}`;
  return `${ok} sur ${total}, ${toFix} à reprendre.`;
}
