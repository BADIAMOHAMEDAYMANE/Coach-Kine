import { EXERCISE_LABEL } from "@/lib/labels";
import type { Exercise } from "@/types/contracts";

const EXERCISES = Object.keys(EXERCISE_LABEL) as Exercise[];

/**
 * Choix de l'exercice : grands boutons radio, utilisables au pouce. `allowed` : exercices du programme du patient
 * (les autres sont grisés, l'API les refuserait) ; null = programme inconnu, aucune restriction.
 */
export function ExercisePicker({
  value,
  onChange,
  disabled,
  allowed = null,
}: Readonly<{
  value: Exercise | null;
  onChange: (exercise: Exercise) => void;
  disabled?: boolean;
  allowed?: readonly Exercise[] | null;
}>) {
  return (
    <fieldset disabled={disabled}>
      <legend className="mb-2 font-semibold">1. Exercice filmé</legend>
      <div className="grid gap-2 sm:grid-cols-2">
        {EXERCISES.map((exercise) => {
          const prescribed = allowed === null || allowed.includes(exercise);
          return (
            <label
              key={exercise}
              className="flex min-h-12 cursor-pointer items-center gap-3 rounded-lg border border-slate-300 px-4 has-checked:border-brand has-checked:bg-brand-mint has-disabled:cursor-not-allowed has-disabled:bg-slate-50 has-disabled:text-slate-500 has-focus-visible:outline-2 has-focus-visible:outline-brand"
            >
              <input
                type="radio"
                name="exercise"
                value={exercise}
                checked={value === exercise}
                disabled={!prescribed}
                onChange={() => onChange(exercise)}
                className="size-5 accent-brand"
              />
              <span className="font-medium">{EXERCISE_LABEL[exercise]}</span>
              {!prescribed && <span className="text-sm">(pas dans votre programme)</span>}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
