// Libellés affichés à l'utilisateur (les valeurs techniques viennent des contrats, en anglais).
import type { Exercise, RepLabel, Role, Status2 } from "@/types/contracts";

export const EXERCISE_LABEL: Record<Exercise, string> = {
  squat: "Squat",
  arm_abduction: "Abduction du bras",
};

export const STATUS_LABEL: Record<Status2, string> = {
  pending: "En attente",
  processing: "Analyse en cours",
  done: "Analyse terminée",
  failed: "Échec",
};

export const ROLE_LABEL: Record<Role, string> = {
  patient: "Patient",
  kine: "Kinésithérapeute",
  admin: "Administrateur",
};

export const REP_LABEL: Record<RepLabel, string> = {
  correct: "Correcte",
  incorrect: "À corriger",
};
