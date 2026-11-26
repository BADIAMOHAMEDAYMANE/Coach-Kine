// Règles d'affichage des vidéos et des résultats d'analyse (C2 VideoDetail, C4 AnalysisResult), sans React.
import type { AnalysisResult, Exercise, Feedback, FailureCode, Repetition, Status2, VideoOut } from "@/types/contracts";
import { ApiRequestError, commonErrorMessage } from "./api-error";
import { API_URL } from "./config";

/** Message français quand une liste ou un détail ne peut pas être chargé. */
export function loadErrorMessage(error: unknown): string {
  if (!(error instanceof ApiRequestError)) return "Impossible de charger les données. Réessayez.";
  const common = commonErrorMessage(error);
  if (common) return common;
  if (error.status === 404) return "Ces données sont introuvables, ou vous n'y avez pas accès.";
  if (error.status === 403) return "Vous n'avez pas accès à ces données.";
  return `Impossible de charger les données : ${error.detail}`;
}

/**
 * Message du détail d'une vidéo. L'API répond 404 pour une vidéo inexistante ou d'un autre patient, et 422 pour un
 * identifiant mal formé dans l'adresse (validation de FastAPI) : dans les deux cas, la vidéo est « introuvable ».
 */
export function videoLoadErrorMessage(error: unknown): string {
  if (error instanceof ApiRequestError && (error.status === 404 || error.status === 422))
    return "Cette vidéo est introuvable, ou vous n'y avez pas accès.";
  return loadErrorMessage(error);
}

/** Intervalle du rafraîchissement automatique tant qu'une analyse n'est pas terminée. */
export const POLL_INTERVAL_MS = 5000;

/** Statuts pour lesquels le résultat peut encore changer. */
const RUNNING: ReadonlySet<Status2> = new Set(["pending", "processing"]);

export function isRunning(status: Status2): status is "pending" | "processing" {
  return RUNNING.has(status);
}

/** Analyse terminée, réussie ou en échec : le résultat ne changera plus. */
export function isFinal(status: Status2): status is "done" | "failed" {
  return status === "done" || status === "failed";
}

export interface ErrorCount {
  code: string;
  /** Message du feedback (catalogue C5 traduit par le backend), ou libellé de repli. */
  label: string;
  count: number;
}

/**
 * Erreurs d'une analyse regroupées par code, avec leur nombre de répétitions : « Le squat n'est pas assez
 * profond. (3) ». Les plus fréquentes d'abord. Le libellé vient de `feedback`, jamais d'une copie du catalogue.
 */
export function errorSummary(reps: readonly Pick<Repetition, "errors">[], feedback: readonly Feedback[]): ErrorCount[] {
  const counts = new Map<string, number>();
  for (const rep of reps) for (const code of rep.errors ?? []) counts.set(code, (counts.get(code) ?? 0) + 1);
  return [...counts]
    .map(([code, count]) => ({
      code,
      count,
      label: feedback.find((f) => f.code === code)?.message_fr ?? `Erreur détectée (${code})`,
    }))
    .sort((a, b) => b.count - a.count || a.code.localeCompare(b.code));
}

/** Vrai si au moins une vidéo attend ou est en cours d'analyse : il faut rafraîchir. */
export function needsPolling(videos: readonly Pick<VideoOut, "status">[] | null): boolean {
  return videos?.some((v) => isRunning(v.status)) ?? false;
}

/** De la plus récente à la plus ancienne (uploaded_at, ISO 8601 UTC). */
export function sortByMostRecent<T extends Pick<VideoOut, "uploaded_at">>(videos: readonly T[]): T[] {
  return [...videos].sort((a, b) => Date.parse(b.uploaded_at) - Date.parse(a.uploaded_at));
}

export interface AnalysisSummary {
  total: number;
  correct: number;
  toFix: number;
}

export function summarize(analysis: Pick<AnalysisResult, "repetitions" | "correct">): AnalysisSummary {
  return { total: analysis.repetitions, correct: analysis.correct, toFix: analysis.repetitions - analysis.correct };
}

/** « 3 répétitions : 2 correctes, 1 à corriger » (accords en nombre). */
export function summaryText({ total, correct, toFix }: AnalysisSummary): string {
  if (total === 0) return "Aucune répétition détectée";
  const reps = `${total} répétition${total > 1 ? "s" : ""}`;
  return `${reps} : ${correct} correcte${correct > 1 ? "s" : ""}, ${toFix} à corriger`;
}

/**
 * Messages de correction d'une répétition : un par code d'erreur, pris dans `feedback` (catalogue C5, traduit par
 * le backend) par rep_index + code. Le frontend ne recopie pas le catalogue : si un code n'a pas de feedback, un
 * libellé de repli est affiché.
 */
export function feedbackForRepetition(rep: Pick<Repetition, "index" | "errors">, feedback: readonly Feedback[]): Feedback[] {
  return (rep.errors ?? []).map(
    (code) =>
      feedback.find((f) => f.rep_index === rep.index && f.code === code) ?? {
        rep_index: rep.index,
        code,
        message_fr: "Mouvement à corriger sur cette répétition.",
        advice_fr: "Revoyez ce passage de la vidéo ou demandez conseil à votre kinésithérapeute.",
      },
  );
}

/** Message et conseil pour le patient selon le code d'échec de l'analyse (C4). */
export const FAILURE_MESSAGE: Record<FailureCode, { title: string; advice: string }> = {
  NO_PERSON_DETECTED: {
    title: "Aucune personne n'a été détectée sur la vidéo.",
    advice: "Vérifiez que tout votre corps est dans le champ, de la tête aux pieds, et que la pièce est bien éclairée.",
  },
  LOW_VISIBILITY: {
    title: "Votre corps n'était pas assez visible pour analyser le mouvement.",
    advice: "Éloignez un peu le téléphone, améliorez la lumière et portez une tenue près du corps.",
  },
  VIDEO_TOO_LONG: {
    title: "La vidéo dépasse 60 secondes.",
    advice: "Filmez une vidéo plus courte : quelques répétitions suffisent.",
  },
  UNSUPPORTED_FORMAT: {
    title: "La vidéo n'a pas pu être lue.",
    advice: "Envoyez une vidéo MP4 ou MOV filmée avec l'appareil photo de votre téléphone.",
  },
  INTERNAL_ERROR: {
    title: "L'analyse a rencontré un problème technique.",
    advice: "Renvoyez la vidéo un peu plus tard. Si le problème continue, prévenez votre kinésithérapeute.",
  },
};

/** Raison courte d'un échec, pour le kiné (tableaux, en-tête du détail). */
export const FAILURE_SHORT: Record<FailureCode, string> = {
  NO_PERSON_DETECTED: "Aucune personne détectée",
  LOW_VISIBILITY: "Corps pas assez visible",
  VIDEO_TOO_LONG: "Vidéo de plus de 60 s",
  UNSUPPORTED_FORMAT: "Vidéo illisible",
  INTERNAL_ERROR: "Erreur technique de l'analyse",
};

/** Ce que mesure `key_angle_deg` selon l'exercice (journaux M2 et M3 : genou au plus bas, bras au plus haut). */
export const KEY_ANGLE_LABEL: Record<Exercise, string> = {
  squat: "Angle du genou au plus bas",
  arm_abduction: "Angle bras / tronc au plus haut",
};

/**
 * Adresse lisible par le lecteur vidéo : `annotated_video_url` peut être relative à l'API (« /videos/… »).
 * null si aucune vidéo, ou si l'adresse de l'API manque pour une adresse relative.
 */
export function resolveMediaUrl(url: string | null | undefined, apiUrl: string = API_URL): string | null {
  if (!url) return null;
  if (/^https?:\/\//i.test(url)) return url;
  if (!apiUrl) return null;
  const path = url.startsWith("/") ? url : `/${url}`;
  return `${apiUrl}${path}`;
}
