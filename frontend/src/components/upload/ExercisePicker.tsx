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
      <legend className="stretch-mid mb-3 text-lg font-[680]">1. Exercice filmé</legend>
      <div className="grid gap-2 sm:grid-cols-2">
        {EXERCISES.map((exercise) => {
          const prescribed = allowed === null || allowed.includes(exercise);
          return (
            <label
              key={exercise}
              className="flex min-h-12 cursor-pointer items-center gap-3 rounded-2xl bg-surface px-4 ring-1 ring-line has-checked:bg-tape-wash has-checked:ring-2 has-checked:ring-tape has-disabled:cursor-not-allowed has-disabled:bg-line-soft has-disabled:text-ink-soft has-focus-visible:outline-3 has-focus-visible:outline-tape"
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
              <span>
                <span className="block font-[600]">{EXERCISE_LABEL[exercise]}</span>
                {!prescribed && <span className="block text-xs">Pas dans votre programme</span>}
              </span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
