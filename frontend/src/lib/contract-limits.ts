// Bornes de saisie du contrat C2 (ProgramItem, CommentIn), lues dans contracts/schemas/ par
// scripts/sync-contracts.mjs : l'interface et le mock valident exactement comme l'API, sans recopier les nombres.
import limits from "@/mocks/contract-limits.json";

export interface Range {
  min: number;
  max: number;
}

/** Champs numériques d'un ProgramItem. */
export type ProgramNumberField = "sets" | "reps" | "frequency_per_week";

/** Bornes du contrat C2 (ProgramItem) : séries, répétitions et fréquence par semaine. */
export const PROGRAM_LIMITS: Readonly<Record<ProgramNumberField, Range>> = limits.ProgramItem;

/** Bornes du contrat C2 (CommentIn.text), en nombre de caractères. */
export const COMMENT_LIMITS: Readonly<Range> = limits.CommentIn.text;
