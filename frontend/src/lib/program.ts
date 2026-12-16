// Règles du programme d'un patient (C2 ProgramItem / Program), sans React : partagées par le formulaire du kiné,
// la carte « Mon programme » du patient et le mock (mêmes bornes que l'API, lues dans le schéma du contrat).
import type { Exercise, ProgramItem } from "@/types/contracts";
import { ApiRequestError, commonErrorMessage } from "./api-error";
import { PROGRAM_LIMITS, type ProgramNumberField } from "./contract-limits";

/** Exercices du contrat (C1), dans l'ordre d'affichage. Une ligne au plus par exercice dans le formulaire. */
export const PROGRAM_EXERCISES: readonly Exercise[] = ["squat", "arm_abduction"];

export const PROGRAM_NUMBER_FIELDS: readonly ProgramNumberField[] = ["sets", "reps", "frequency_per_week"];

/** Unité de chaque champ numérique, pour les messages (« de 1 à 10 séries »). */
const UNIT: Record<ProgramNumberField, string> = {
  sets: "séries",
  reps: "répétitions",
  frequency_per_week: "fois par semaine",
};

/** Ligne du formulaire : les nombres restent du texte tant qu'ils sont en cours de saisie. */
export interface ProgramDraftRow {
  exercise: Exercise;
  sets: string;
  reps: string;
  frequency_per_week: string;
  instructions: string;
}

export type RowErrors = Partial<Record<ProgramNumberField, string>>;

export function toDraft(items: readonly ProgramItem[]): ProgramDraftRow[] {
  return items.map((item) => ({
    exercise: item.exercise,
    sets: String(item.sets),
    reps: String(item.reps),
    frequency_per_week: String(item.frequency_per_week),
    instructions: item.instructions ?? "",
  }));
}

/** Nouvelle ligne vide : aucune valeur n'est proposée à la place du kiné. */
export function emptyRow(exercise: Exercise): ProgramDraftRow {
  return { exercise, sets: "", reps: "", frequency_per_week: "", instructions: "" };
}

/** Exercices qui n'ont pas encore de ligne (pour les boutons « Ajouter »). */
export function missingExercises(rows: readonly ProgramDraftRow[]): Exercise[] {
  const present = new Set(rows.map((r) => r.exercise));
  return PROGRAM_EXERCISES.filter((e) => !present.has(e));
}

function parseCount(value: string): number | null {
  const text = value.trim();
  return /^\d{1,3}$/.test(text) ? Number(text) : null;
}

/** Valeur suivante d'un bouton − / + : part du minimum si la saisie n'est pas un nombre, reste dans les bornes. */
export function stepValue(value: string, delta: number, min: number, max: number): string {
  const current = /^\d+$/.test(value.trim()) ? Number(value.trim()) : min - delta;
  return String(Math.min(max, Math.max(min, current + delta)));
}

/** Message d'erreur d'un champ numérique, ou null s'il respecte les bornes du contrat. */
export function fieldError(field: ProgramNumberField, value: string): string | null {
  const { min, max } = PROGRAM_LIMITS[field];
  const unit = UNIT[field];
  if (!value.trim()) return `Obligatoire : de ${min} à ${max} ${unit}.`;
  const count = parseCount(value);
  if (count === null) return `Nombre entier attendu : de ${min} à ${max} ${unit}.`;
  if (count < min || count > max) return `De ${min} à ${max} ${unit}.`;
  return null;
}

export function rowErrors(row: ProgramDraftRow): RowErrors {
  const errors: RowErrors = {};
  for (const field of PROGRAM_NUMBER_FIELDS) {
    const error = fieldError(field, row[field]);
    if (error) errors[field] = error;
  }
  return errors;
}

/** Liste envoyée par PUT, ou null si une ligne est invalide. Consignes sans espaces superflus. */
export function draftToItems(rows: readonly ProgramDraftRow[]): ProgramItem[] | null {
  if (rows.some((row) => Object.keys(rowErrors(row)).length > 0)) return null;
  return rows.map((row) => ({
    exercise: row.exercise,
    sets: Number(row.sets.trim()),
    reps: Number(row.reps.trim()),
    frequency_per_week: Number(row.frequency_per_week.trim()),
    instructions: row.instructions.trim(),
  }));
}

/** Forme normalisée d'un brouillon : deux brouillons équivalents (« 3 » et « 3 ») ont la même clé. */
export function draftKey(rows: readonly ProgramDraftRow[]): string {
  return JSON.stringify(
    rows.map((r) => [r.exercise, r.sets.trim(), r.reps.trim(), r.frequency_per_week.trim(), r.instructions.trim()]),
  );
}

/**
 * Problème d'un élément reçu par le mock, comme la validation de l'API (ProgramItem), ou null s'il est valide.
 * Le contrat accepte une liste vide et n'interdit pas deux lignes du même exercice.
 */
export function programItemProblem(item: ProgramItem): string | null {
  if (!PROGRAM_EXERCISES.includes(item.exercise)) return `exercise : valeur inconnue « ${String(item.exercise)} »`;
  for (const field of PROGRAM_NUMBER_FIELDS) {
    const value = item[field];
    const { min, max } = PROGRAM_LIMITS[field];
    if (!Number.isInteger(value) || value < min || value > max) return `${field} : entier de ${min} à ${max} attendu`;
  }
  if (item.instructions !== undefined && typeof item.instructions !== "string") return "instructions : texte attendu";
  return null;
}

/** « 3 séries × 10 répétitions, 3 fois par semaine ». */
export function describeItem(item: ProgramItem): string {
  const sets = item.sets > 1 ? "séries" : "série";
  const reps = item.reps > 1 ? "répétitions" : "répétition";
  return `${item.sets} ${sets} × ${item.reps} ${reps}, ${item.frequency_per_week} fois par semaine`;
}

/** Message français quand le programme n'a pas pu être enregistré (la saisie est conservée). */
export function programErrorMessage(error: unknown): string {
  if (!(error instanceof ApiRequestError)) return "Le programme n'a pas pu être enregistré. Réessayez.";
  const common = commonErrorMessage(error);
  if (common) return common;
  if (error.status === 403) return "Vous ne pouvez modifier que le programme de vos patients.";
  if (error.status === 404) return "Ce patient est introuvable : il ne fait peut-être plus partie de vos patients.";
  if (error.status === 422) return `Programme refusé par le serveur : ${error.detail}`;
  return `Le programme n'a pas pu être enregistré : ${error.detail}`;
}
