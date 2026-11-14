import { EXERCISE_FRAMING, FRAMING_TIPS } from "@/lib/framing";
import type { Exercise } from "@/types/contracts";

/** Consignes de cadrage, générales puis propres à l'exercice choisi. */
export function FramingTips({ exercise }: Readonly<{ exercise: Exercise | null }>) {
  return (
    <section aria-labelledby="framing-title" className="rounded-lg bg-brand-mint p-4">
      <h2 id="framing-title" className="mb-2 font-semibold text-brand-dark">
        Bien se filmer
      </h2>
      <ul className="list-disc space-y-1 pl-5 text-sm">
        {exercise && <li className="font-medium">{EXERCISE_FRAMING[exercise]}</li>}
        {FRAMING_TIPS.map((tip) => (
          <li key={tip}>{tip}</li>
        ))}
      </ul>
    </section>
  );
}
