// Données du mode mock, construites UNIQUEMENT à partir des exemples officiels des contrats
// (contracts/examples/, copiés dans src/mocks/ par scripts/sync-contracts.mjs). Seuls les champs nécessaires
// pour obtenir chaque état (identifiant, statut, date d'envoi) sont changés : voir docs/api-client-et-mock.md.
import armDoneExample from "@/mocks/analysis_result_done_arm_abduction.json";
import failedExample from "@/mocks/analysis_result_failed.json";
import seedExample from "@/mocks/seed.json";
import videoDetailExample from "@/mocks/video_detail.json";
import weeklyReportExample from "@/mocks/webhook_weekly_report.json";
import type { AnalysisResult, Exercise, SeedData, UsageStats, VideoDetail } from "@/types/contracts";

/**
 * TypeScript type les fichiers JSON trop largement (string au lieu des valeurs autorisées) : on les ramène au
 * type du contrat. Les exemples sont validés par les tests de contrat (pytest contracts/tests) et la cohérence
 * des variantes par src/lib/mock/data.test.ts.
 */
function contractExample<T>(json: unknown): T {
  return structuredClone(json) as T;
}

export const seed = contractExample<SeedData>(seedExample);
export const usageStats = contractExample<UsageStats>(weeklyReportExample.stats);

/** Vidéo d'exemple de C2 : squat de Patient Un, analyse réussie, feedback et commentaire du kiné. */
const doneSquat = contractExample<VideoDetail>(videoDetailExample);
const armDoneAnalysis = contractExample<AnalysisResult>(armDoneExample);
const failedAnalysis = contractExample<AnalysisResult>(failedExample);

const PATIENT_1 = doneSquat.patient_id; // patient1@demo.local
const PATIENT_2 = "5c6d7e8f-9a0b-4c1d-9e2f-3a4b5c6d7e8f"; // patient2@demo.local (seed.json)

/** Vidéo sans résultat (en attente ou en cours) : le backend ne renvoie ni analyse, ni feedback, ni commentaire. */
function withoutAnalysis(base: VideoDetail, changes: Pick<VideoDetail, "id" | "status" | "uploaded_at">): VideoDetail {
  return { ...base, ...changes, analysis: null, feedback: [], annotated_video_url: null, comments: [] };
}

/**
 * Les 5 vidéos du mock : Patient Un voit les 4 états (pending, processing, done, failed), Patient Deux une
 * abduction du bras réussie (exemple C4 du bras, sans feedback : le texte de repli du frontend s'affiche).
 */
export const mockVideos: readonly VideoDetail[] = [
  withoutAnalysis(doneSquat, {
    id: "1e4f7a2b-3c5d-4e6f-8a9b-0c1d2e3f4a5b",
    status: "pending",
    uploaded_at: "2026-11-14T09:30:00Z",
  }),
  withoutAnalysis(doneSquat, {
    id: "2f5a8b3c-4d6e-4f7a-9b0c-1d2e3f4a5b6c",
    status: "processing",
    uploaded_at: "2026-11-13T18:00:00Z",
  }),
  doneSquat,
  {
    id: "3a6b9c4d-5e7f-4a8b-8c1d-2e3f4a5b6c7d",
    patient_id: PATIENT_1,
    exercise: failedAnalysis.exercise,
    status: failedAnalysis.status,
    uploaded_at: "2026-11-11T10:15:00Z",
    duration_s: failedAnalysis.duration_s,
    analysis: failedAnalysis,
    feedback: [],
    annotated_video_url: null,
    comments: [],
  },
  {
    // identifiant repris du chemin annotated_video de l'exemple du bras
    id: "2b6e1d4a-8c3f-4e7b-9a15-6f0d3c2e8b41",
    patient_id: PATIENT_2,
    exercise: armDoneAnalysis.exercise,
    status: armDoneAnalysis.status,
    uploaded_at: "2026-11-10T16:45:00Z",
    duration_s: armDoneAnalysis.duration_s,
    analysis: armDoneAnalysis,
    feedback: [],
    annotated_video_url: null,
    comments: [],
  },
];

/** Résultat « terminé » utilisé pour une vidéo envoyée en mode mock, selon l'exercice. */
export function doneTemplate(exercise: Exercise): VideoDetail {
  if (exercise === "squat") return structuredClone(doneSquat);
  return structuredClone(mockVideos[4]);
}
