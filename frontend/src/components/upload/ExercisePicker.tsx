import { EXERCISE_LABEL } from "@/lib/labels";
import type { Exercise } from "@/types/contracts";

const EXERCISES = Object.keys(EXERCISE_LABEL) as Exercise[];

/** Choix de l'exercice : grands boutons radio, utilisables au pouce. */
export function ExercisePicker({
  value,
  onChange,
  disabled,
}: Readonly<{ value: Exercise | null; onChange: (exercise: Exercise) => void; disabled?: boolean }>) {
  return (
    <fieldset disabled={disabled}>
      <legend className="mb-2 font-semibold">1. Exercice filmé</legend>
      <div className="grid gap-2 sm:grid-cols-2">
        {EXERCISES.map((exercise) => (
          <label
            key={exercise}
            className="flex min-h-12 cursor-pointer items-center gap-3 rounded-lg border border-slate-300 px-4 has-checked:border-brand has-checked:bg-brand-mint has-focus-visible:outline-2 has-focus-visible:outline-brand"
          >
            <input
              type="radio"
              name="exercise"
              value={exercise}
              checked={value === exercise}
              onChange={() => onChange(exercise)}
              className="size-5 accent-brand"
            />
            <span className="font-medium">{EXERCISE_LABEL[exercise]}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
