// Consignes de cadrage affichées avant l'envoi. Elles conditionnent la détection du squelette (MediaPipe) :
// personne absente ou points peu visibles → échec NO_PERSON_DETECTED / LOW_VISIBILITY (C4).
import type { Exercise } from "@/types/contracts";
import { MAX_VIDEO_SECONDS } from "./constants";

export const FRAMING_TIPS: readonly string[] = [
  "Tout le corps visible, de la tête aux pieds, avec un peu de marge autour.",
  "Téléphone posé et stable (pas tenu à la main), à hauteur de hanche, à 2 ou 3 mètres.",
  "Pièce bien éclairée, sans fenêtre ni lampe forte derrière vous.",
  "Une seule personne dans le champ.",
  "Tenue près du corps, de préférence sur un fond uni.",
  `${MAX_VIDEO_SECONDS} secondes au maximum : quelques répétitions suffisent.`,
];

/**
 * Orientation par exercice. Squat : « de face, légèrement de biais » est la proposition de M2 (journal M2,
 * M2.7 et M2.8 : de profil, les erreurs latérales ne sont pas jugées), à valider en réunion.
 */
export const EXERCISE_FRAMING: Record<Exercise, string> = {
  squat: "Placez-vous de face, légèrement de biais (10 à 30°), les pieds bien visibles.",
  arm_abduction: "Placez-vous de face ; le bras doit rester visible jusqu'au-dessus de la tête.",
};
