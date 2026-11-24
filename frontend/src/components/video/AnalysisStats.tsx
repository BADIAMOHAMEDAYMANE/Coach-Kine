import { summarize } from "@/lib/results";
import type { AnalysisResult } from "@/types/contracts";

/** Cartes chiffrées d'une analyse terminée : répétitions, correctes, à corriger. */
export function AnalysisStats({ analysis }: Readonly<{ analysis: Pick<AnalysisResult, "repetitions" | "correct"> }>) {
  const { total, correct, toFix } = summarize(analysis);
  const tiles = [
    { label: "Répétitions", value: total, className: "bg-brand-mint text-brand-dark" },
    { label: "Correctes", value: correct, className: "bg-green-50 text-green-900" },
    { label: "À corriger", value: toFix, className: "bg-orange-50 text-warn-dark" },
  ];
  return (
    <dl className="grid grid-cols-3 gap-2 sm:gap-3">
      {tiles.map((tile) => (
        <div key={tile.label} className={`rounded-lg p-3 text-center ${tile.className}`}>
          <dt className="text-xs font-medium sm:text-sm">{tile.label}</dt>
          <dd className="text-2xl font-bold sm:text-3xl">{tile.value}</dd>
        </div>
      ))}
    </dl>
  );
}
