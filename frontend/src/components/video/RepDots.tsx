import { REP_LABEL } from "@/lib/labels";
import type { Repetition } from "@/types/contracts";

/**
 * Frise des répétitions : une pastille numérotée par répétition. Correcte : pleine, verte. À corriger : contour
 * orange épais avec un point. La forme change avec la couleur, et chaque pastille a un libellé pour les lecteurs
 * d'écran. Réutilisée par le tableau du kiné et par le détail d'une vidéo.
 */
export function RepDots({ reps, size = "md" }: Readonly<{ reps: readonly Repetition[]; size?: "sm" | "md" }>) {
  const dimensions = size === "sm" ? "size-6 text-[0.7rem]" : "size-8 text-sm";
  return (
    <ol className="flex flex-wrap gap-1.5" aria-label="Répétitions">
      {reps.map((rep) => {
        const correct = rep.label === "correct";
        return (
          <li
            key={rep.index}
            title={`Répétition ${rep.index} : ${REP_LABEL[rep.label]}`}
            className={`relative inline-flex items-center justify-center rounded-full font-semibold ${dimensions} ${
              correct ? "bg-green-700 text-white" : "border-2 border-orange-500 bg-orange-50 text-warn-dark"
            }`}
          >
            <span aria-hidden="true">{rep.index}</span>
            {!correct && <span aria-hidden="true" className="absolute -right-0.5 -top-0.5 size-2 rounded-full bg-orange-500" />}
            <span className="sr-only">
              Répétition {rep.index} : {REP_LABEL[rep.label]}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
