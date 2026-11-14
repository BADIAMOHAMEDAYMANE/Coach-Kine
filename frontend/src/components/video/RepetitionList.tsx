import { formatSeconds } from "@/lib/format";
import { REP_LABEL } from "@/lib/labels";
import { feedbackForRepetition, KEY_ANGLE_LABEL } from "@/lib/results";
import type { Exercise, Feedback, Repetition } from "@/types/contracts";
import { FeedbackItem } from "./FeedbackItem";

/**
 * Résultat répétition par répétition : moment, correcte / à corriger (texte + symbole + couleur), angle clé, et
 * pour chaque erreur son message et son conseil. `onSeek` (si la vidéo annotée est disponible) : aller au moment.
 */
export function RepetitionList({
  exercise,
  reps,
  feedback,
  onSeek,
}: Readonly<{
  exercise: Exercise;
  reps: readonly Repetition[];
  feedback: readonly Feedback[];
  onSeek?: (seconds: number) => void;
}>) {
  return (
    <ol className="space-y-3">
      {reps.map((rep) => {
        const correct = rep.label === "correct";
        const messages = feedbackForRepetition(rep, feedback);
        return (
          <li
            key={rep.index}
            className={`rounded-lg border-l-4 bg-white p-4 shadow-sm ring-1 ring-slate-200 ${correct ? "border-l-green-600" : "border-l-orange-500"}`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-semibold">Répétition {rep.index}</h3>
              <span className={`text-sm font-semibold ${correct ? "text-green-800" : "text-warn-dark"}`}>
                <span aria-hidden="true">{correct ? "✓ " : "⚠ "}</span>
                {REP_LABEL[rep.label]}
              </span>
            </div>
            <p className="mt-1 text-sm text-slate-600">
              De {formatSeconds(rep.start_s)} à {formatSeconds(rep.end_s)}
              {rep.key_angle_deg != null && (
                <>
                  {" "}
                  · {KEY_ANGLE_LABEL[exercise]} : {Math.round(rep.key_angle_deg)}°
                </>
              )}
            </p>
            {messages.length > 0 && (
              <ul className="mt-3 space-y-2" aria-label={`Corrections de la répétition ${rep.index}`}>
                {messages.map((f) => (
                  <FeedbackItem key={f.code} feedback={f} />
                ))}
              </ul>
            )}
            {onSeek && (
              <button
                type="button"
                onClick={() => onSeek(rep.start_s)}
                className="mt-3 min-h-11 rounded-md border border-brand px-3 text-sm font-medium text-brand-dark hover:bg-brand-mint focus-visible:outline-2 focus-visible:outline-brand"
              >
                Voir dans la vidéo ({formatSeconds(rep.start_s)})
              </button>
            )}
          </li>
        );
      })}
    </ol>
  );
}
