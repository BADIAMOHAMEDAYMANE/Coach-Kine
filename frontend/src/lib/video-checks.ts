// Contrôles d'une vidéo AVANT l'envoi (C1 : MP4 / MOV, ≤ 60 s, ≤ 50 Mo). L'API refait les mêmes contrôles.
import { ApiRequestError, CLIENT_ERROR } from "./api-error";
import { ACCEPTED_VIDEO_EXTENSIONS, MAX_VIDEO_BYTES, MAX_VIDEO_MB, MAX_VIDEO_SECONDS } from "./constants";
import { formatDuration, formatMegabytes } from "./format";
import type { Exercise } from "@/types/contracts";

export interface VideoProblem {
  code: "EMPTY" | "EXTENSION" | "SIZE" | "DURATION";
  message: string;
}

/** Vidéo choisie dans le formulaire d'envoi. */
export interface SelectedVideo {
  file: File;
  /** URL locale (blob:) de l'aperçu ; null si le fichier est refusé avant lecture. */
  previewUrl: string | null;
  problems: VideoProblem[];
  /** reading : durée en cours de lecture ; unknown : le navigateur ne sait pas lire la durée ; skipped : refusé avant. */
  durationState: "reading" | "ok" | "unknown" | "skipped";
  durationS: number | null;
}

/** Étapes manquantes avant l'envoi (le bouton reste désactivé tant que la liste n'est pas vide). */
export function missingSteps(
  exercise: Exercise | null,
  selected: Pick<SelectedVideo, "durationState" | "problems"> | null,
  consent: boolean,
): string[] {
  const missing: string[] = [];
  if (!exercise) missing.push("choisir l'exercice");
  if (!selected) missing.push("ajouter une vidéo");
  else if (selected.durationState === "reading") missing.push("attendre la vérification de la vidéo");
  else if (selected.problems.length > 0) missing.push("choisir une vidéo valide");
  if (!consent) missing.push("donner votre consentement");
  return missing;
}

/** Extension et taille (lues sans ouvrir la vidéo). */
export function checkVideoFile(file: Pick<File, "name" | "size">): VideoProblem[] {
  const problems: VideoProblem[] = [];
  const name = file.name.toLowerCase();
  if (!ACCEPTED_VIDEO_EXTENSIONS.some((ext) => name.endsWith(ext)))
    problems.push({ code: "EXTENSION", message: "Format non accepté : choisissez une vidéo MP4 ou MOV." });
  if (file.size === 0) problems.push({ code: "EMPTY", message: "Ce fichier est vide." });
  else if (file.size > MAX_VIDEO_BYTES)
    problems.push({
      code: "SIZE",
      message: `Vidéo trop lourde (${formatMegabytes(file.size)}) : ${MAX_VIDEO_MB} Mo au maximum. Filmez une vidéo plus courte.`,
    });
  return problems;
}

/** Même règle que l'IA (ai/core/analyze.py) : durée arrondie au dixième de seconde, ≤ 60 s. */
export function checkVideoDuration(seconds: number): VideoProblem | null {
  if (Math.round(seconds * 10) / 10 <= MAX_VIDEO_SECONDS) return null;
  return {
    code: "DURATION",
    message: `Vidéo trop longue (${formatDuration(seconds)}) : ${MAX_VIDEO_SECONDS} secondes au maximum.`,
  };
}

/**
 * Durée lue par un élément <video> invisible (événement loadedmetadata), sans télécharger ni envoyer la vidéo.
 * Rejette si le navigateur ne sait pas lire le fichier (ex. MOV en HEVC sur un ordinateur sans le codec).
 */
export function readVideoDuration(file: Blob, timeoutMs = 15000): Promise<number> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const video = document.createElement("video");
    const finish = (action: () => void) => {
      clearTimeout(timer);
      video.removeAttribute("src");
      video.load();
      URL.revokeObjectURL(url);
      action();
    };
    const timer = setTimeout(() => finish(() => reject(new Error("timeout"))), timeoutMs);
    video.preload = "metadata";
    video.muted = true;
    video.onloadedmetadata = () => {
      const { duration } = video;
      finish(() => (Number.isFinite(duration) ? resolve(duration) : reject(new Error("durée inconnue"))));
    };
    video.onerror = () => finish(() => reject(new Error("vidéo illisible")));
    video.src = url;
  });
}

/** Message français d'un échec d'envoi. */
export function uploadErrorMessage(error: unknown): string {
  if (!(error instanceof ApiRequestError)) return "L'envoi a échoué. Réessayez.";
  if (error.code === CLIENT_ERROR.ABORTED) return "Envoi annulé.";
  if (error.code === CLIENT_ERROR.NETWORK)
    return "Le serveur est injoignable. Vérifiez votre connexion (le Wi-Fi est conseillé) puis réessayez.";
  if (error.code === CLIENT_ERROR.CONFIG) return "Application mal configurée : adresse de l'API manquante.";
  if (error.status === 413) return `Vidéo trop lourde pour le serveur (${MAX_VIDEO_MB} Mo au maximum).`;
  if (error.status === 415 || error.status === 422) return `Vidéo refusée par le serveur : ${error.detail}`;
  if (error.status === 403) return "Votre compte ne permet pas d'envoyer de vidéo.";
  if (error.status >= 500) return "Le serveur a rencontré une erreur. Réessayez dans un instant.";
  return `L'envoi a échoué : ${error.detail}`;
}
