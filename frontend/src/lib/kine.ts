// Règles de l'espace kiné, sans React : regroupement des vidéos par patient, nouvelles vidéos, patient affiché.
import type { UserOut, VideoOut } from "@/types/contracts";
import { formatDate } from "./format";
import { EXERCISE_LABEL } from "./labels";
import { isRunning } from "./results";
import { newVideoIds, type SeenByPatient } from "./seen-videos";

export interface PatientSummary {
  patient: UserOut;
  /** Vidéos du patient, plus récentes d'abord (ordre de la liste reçue). */
  videos: VideoOut[];
  /** Vidéos terminées (done, failed) jamais consultées par le kiné. */
  newIds: Set<string>;
  /** Analyses en attente ou en cours. */
  running: number;
}

/** Vidéos d'un patient, dans l'ordre de la liste (déjà triée de la plus récente à la plus ancienne). */
export function videosOfPatient(videos: readonly VideoOut[], patientId: string): VideoOut[] {
  return videos.filter((v) => v.patient_id === patientId);
}

export function summarizePatients(
  patients: readonly UserOut[],
  videos: readonly VideoOut[],
  seen: SeenByPatient,
): PatientSummary[] {
  return patients.map((patient) => {
    const own = videosOfPatient(videos, patient.id);
    return {
      patient,
      videos: own,
      newIds: newVideoIds(own, seen[patient.id]),
      running: own.filter((v) => isRunning(v.status)).length,
    };
  });
}

/** Patient affiché par défaut sur /kine (ordinateur) : le premier qui a des nouvelles vidéos, sinon le premier. */
export function defaultPatientId(summaries: readonly PatientSummary[]): string | null {
  return (summaries.find((s) => s.newIds.size > 0) ?? summaries[0])?.patient.id ?? null;
}

/**
 * Ligne secondaire d'un patient. Le contrat ne donne ni date de début de suivi ni pathologie : on affiche la
 * dernière vidéo envoyée, sinon l'e-mail.
 */
export function secondaryLine(summary: Pick<PatientSummary, "patient" | "videos">): string {
  const last = summary.videos[0];
  if (!last) return summary.patient.email;
  return `Dernière vidéo : ${EXERCISE_LABEL[last.exercise]}, ${formatDate(last.uploaded_at)}`;
}

/** « 3 vidéos · 1 nouvelle vidéo analysée » (accords en nombre). */
export function patientSubtitle(summary: Pick<PatientSummary, "videos" | "newIds" | "running">): string {
  const parts = [plural(summary.videos.length, "vidéo", "vidéos")];
  const fresh = summary.newIds.size;
  if (fresh > 0) parts.push(`${fresh} ${fresh > 1 ? "nouvelles vidéos analysées" : "nouvelle vidéo analysée"}`);
  if (summary.running > 0) parts.push(`${plural(summary.running, "analyse", "analyses")} en cours`);
  return parts.join(" · ");
}

export function plural(count: number, one: string, many: string): string {
  return `${count} ${count > 1 ? many : one}`;
}
