import { errorSummary } from "@/lib/results";
import type { Feedback, Repetition } from "@/types/contracts";

/**
 * Erreurs détectées, regroupées par type avec leur nombre : « Le squat n'est pas assez profond. (2) ».
 * `compact` : une ligne par erreur, pour les tableaux ; sinon une liste avec le nombre de répétitions.
 */
export function ErrorSummary({
  reps,
  feedback,
  compact = false,
}: Readonly<{ reps: readonly Repetition[]; feedback: readonly Feedback[]; compact?: boolean }>) {
  const errors = errorSummary(reps, feedback);
  if (errors.length === 0) {
    return <p className={compact ? "text-sm text-green-800" : "text-green-800"}>Aucune erreur détectée.</p>;
  }
  if (compact) {
    return (
      <ul className="space-y-0.5 text-sm">
        {errors.map((e) => (
          <li key={e.code}>
            {e.label} <span className="font-semibold text-warn-dark">({e.count})</span>
          </li>
        ))}
      </ul>
    );
  }
  return (
    <ul className="space-y-2">
      {errors.map((e) => (
        <li key={e.code} className="flex items-start justify-between gap-3 rounded-md bg-orange-50 p-3">
          <span className="font-medium text-warn-dark">{e.label}</span>
          <span className="shrink-0 text-sm text-slate-700">
            {e.count} répétition{e.count > 1 ? "s" : ""}
          </span>
        </li>
      ))}
    </ul>
  );
}
