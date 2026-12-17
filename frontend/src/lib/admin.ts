// Calculs de l'espace admin à partir de `UsageStats` (C2) seulement : chiffres agrégés, jamais de contenu ni de nom.
import type { KineUsage, UsageStats, WeekUsage } from "@/types/contracts";

/**
 * Évolution des vidéos entre les deux dernières semaines de `by_week`, en % arrondi ; null s'il n'y a pas deux
 * semaines ou si la semaine précédente est vide (pas de division par zéro).
 */
export function weeklyChange(byWeek: readonly WeekUsage[]): number | null {
  if (byWeek.length < 2) return null;
  const previous = byWeek.at(-2)?.videos ?? 0;
  const last = byWeek.at(-1)?.videos ?? 0;
  if (previous === 0) return null;
  return Math.round(((last - previous) / previous) * 100);
}

/** « Kinés avec au moins une vidéo » sur la période (calculé depuis `by_kine`). */
export function kinesWithVideos(byKine: readonly KineUsage[]): number {
  return byKine.filter((k) => k.videos > 0).length;
}

export interface KineRow extends KineUsage {
  /** « Kiné 1 », « Kiné 2 »… : C2 ne donne pas de nom dans `UsageStats` (seulement `kine_id`). */
  label: string;
}

/** Kinés les plus actifs d'abord, désignés par un numéro (aucun nom : C2 ne le fournit pas sur /admin/*). */
export function kineRows(byKine: readonly KineUsage[]): KineRow[] {
  return [...byKine]
    .sort((a, b) => b.videos - a.videos || b.patients - a.patients || a.kine_id.localeCompare(b.kine_id))
    .map((k, i) => ({ ...k, label: `Kiné ${i + 1}` }));
}

/** Semaine la plus récente (dernière de `by_week`), ou null. */
export function lastWeek(stats: Pick<UsageStats, "by_week">): WeekUsage | null {
  return stats.by_week?.at(-1) ?? null;
}
