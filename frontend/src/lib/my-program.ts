// Programme du patient connecté (GET /me/program), partagé par la carte « Mon programme » et la page d'envoi.
import type { Exercise, Program } from "@/types/contracts";
import { api, ApiRequestError } from "./api";

/** GET /me/program ; NOT_FOUND = pas encore de programme (affiché comme tel, pas comme une erreur). */
export function loadMyProgram(): Promise<{ program: Program | null }> {
  return api.getMyProgram().then(
    (program) => ({ program }),
    (e: unknown) => {
      if (e instanceof ApiRequestError && e.status === 404) return { program: null };
      throw e;
    },
  );
}

/**
 * Exercices que le patient peut envoyer : ceux de son programme (règle de l'API, M4.11 : sinon 409
 * EXERCISE_NOT_IN_PROGRAM). null si le programme n'a pas pu être lu : l'interface ne restreint rien, l'API décide.
 */
export function loadPrescribedExercises(): Promise<{ exercises: Exercise[] | null }> {
  return loadMyProgram().then(
    ({ program }) => ({ exercises: [...new Set((program?.items ?? []).map((item) => item.exercise))] }),
    () => ({ exercises: null }),
  );
}

/**
 * Exercice retenu : le choix du patient s'il est autorisé ; sinon, le seul exercice prescrit s'il n'y en a qu'un.
 * `allowed` null (programme inconnu) : aucune restriction.
 */
export function chosenExercise(choice: Exercise | null, allowed: readonly Exercise[] | null): Exercise | null {
  if (allowed === null) return choice;
  if (choice && allowed.includes(choice)) return choice;
  return allowed.length === 1 ? allowed[0] : null;
}
