// Données du mode mock, construites à partir des exemples officiels des contrats (contracts/examples/, copiés dans
// src/mocks/ par scripts/sync-contracts.mjs) et des catalogues de messages C5 (data/catalogs/, convertis en
// src/mocks/catalogs.json). Les résultats ajoutés respectent les règles de C4 (vérifiées par data.test.ts).
// Détail : docs/api-client-et-mock.md et docs/espace-kine.md.
import armDoneExample from "@/mocks/analysis_result_done_arm_abduction.json";
import failedExample from "@/mocks/analysis_result_failed.json";
import catalogsJson from "@/mocks/catalogs.json";
import seedExample from "@/mocks/seed.json";
import videoDetailExample from "@/mocks/video_detail.json";
import weeklyReportExample from "@/mocks/webhook_weekly_report.json";
import type {
  AnalysisFailure,
  AnalysisResult,
  CatalogEntry,
  Exercise,
  Feedback,
  Program,
  Repetition,
  SeedData,
  UsageStats,
  WeekUsage,
  VideoDetail,
} from "@/types/contracts";

/**
 * TypeScript type les fichiers JSON trop largement (string au lieu des valeurs autorisées) : on les ramène au
 * type du contrat. Les exemples sont validés par les tests de contrat (pytest contracts/tests) et la cohérence
 * des variantes par src/lib/mock/data.test.ts.
 */
function contractExample<T>(json: unknown): T {
  return structuredClone(json) as T;
}

export const seed = contractExample<SeedData>(seedExample);

/** seed.json ne date pas les programmes : date fixe du mock pour `Program.updated_at`. */
export const SEED_PROGRAM_UPDATED_AT = "2026-11-02T09:00:00Z";

/** Programme de démo d'un patient (seed.json, C7), au format `Program` de C2 ; null s'il n'en a pas. */
export function seedProgram(patientId: string): Program | null {
  const program = seed.programs?.find((p) => p.patient_id === patientId);
  if (!program) return null;
  const items = program.items.map((item) => ({ ...item, instructions: item.instructions ?? "" }));
  return { patient_id: patientId, items, updated_at: SEED_PROGRAM_UPDATED_AT };
}
/** Semaines ajoutées avant la semaine de l'exemple officiel, pour un graphique sur 4 semaines (comme l'API par défaut). */
const EARLIER_WEEKS: WeekUsage[] = [
  { week_start: "2026-10-19", videos: 3, minutes_analyzed: 1.2 },
  { week_start: "2026-10-26", videos: 4, minutes_analyzed: 1.6 },
  { week_start: "2026-11-02", videos: 5, minutes_analyzed: 2.1 },
];

/**
 * Statistiques admin du mock : la semaine de `webhook_weekly_report.json` précédée de 3 semaines, période et totaux
 * recalculés pour rester cohérents (somme des semaines) ; mêmes kinés et patients que l'exemple.
 */
function mockUsageStats(): UsageStats {
  const example = contractExample<UsageStats>(weeklyReportExample.stats);
  const byWeek = [...EARLIER_WEEKS, ...(example.by_week ?? [])];
  const videos = byWeek.reduce((n, w) => n + w.videos, 0);
  const minutes = Math.round(byWeek.reduce((n, w) => n + w.minutes_analyzed, 0) * 10) / 10;
  return {
    ...example,
    period_start: byWeek[0].week_start,
    videos_uploaded: videos,
    minutes_analyzed: minutes,
    by_kine: (example.by_kine ?? []).map((k) => ({ ...k, videos })),
    by_week: byWeek,
  };
}

export const usageStats = mockUsageStats();
/** Catalogues C5 (squat et bras) : seule source des messages du mock. */
export const catalog = contractExample<CatalogEntry[]>(catalogsJson);

/** Vidéo d'exemple de C2 : squat de Patient Un, analyse réussie, feedback et commentaire du kiné. */
const doneSquat = contractExample<VideoDetail>(videoDetailExample);
const armDoneAnalysis = contractExample<AnalysisResult>(armDoneExample);
const failedAnalysis = contractExample<AnalysisResult>(failedExample);

const PATIENT_1 = doneSquat.patient_id; // patient1@demo.local
const PATIENT_2 = "5c6d7e8f-9a0b-4c1d-9e2f-3a4b5c6d7e8f"; // patient2@demo.local (seed.json)

/**
 * Feedback d'une analyse, comme le backend le construit (C5) : un message par code d'erreur de chaque répétition,
 * pris dans le catalogue de l'exercice. Un code absent du catalogue est ignoré (le frontend affiche alors un repli).
 */
export function catalogFeedback(analysis: Pick<AnalysisResult, "exercise" | "reps">): Feedback[] {
  return (analysis.reps ?? []).flatMap((rep) =>
    (rep.errors ?? []).flatMap((code) => {
      const entry = catalog.find((c) => c.exercise === analysis.exercise && c.code === code);
      return entry ? [{ rep_index: rep.index, code, message_fr: entry.message_fr, advice_fr: entry.advice_fr }] : [];
    }),
  );
}

/** Analyse « done » cohérente par construction : repetitions = nombre de reps, correct = reps correctes (C4). */
function doneAnalysis(exercise: Exercise, durationS: number, reps: Repetition[]): AnalysisResult {
  return {
    schema_version: "1.0",
    exercise,
    status: "done",
    model_version: exercise === "squat" ? doneSquat.analysis?.model_version : armDoneAnalysis.model_version,
    fps: 30,
    duration_s: durationS,
    repetitions: reps.length,
    correct: reps.filter((r) => r.label === "correct").length,
    reps,
    annotated_video: null,
    failure: null,
  };
}

/** Analyse « failed » (C4) : failure obligatoire, aucune répétition. */
function failedAnalysisOf(exercise: Exercise, durationS: number, failure: AnalysisFailure): AnalysisResult {
  return { ...failedAnalysis, exercise, duration_s: durationS, failure };
}

const rep = (
  index: number,
  start_s: number,
  end_s: number,
  key_angle_deg: number,
  errors: string[] = [],
): Repetition => ({
  index,
  start_s,
  end_s,
  label: errors.length ? "incorrect" : "correct",
  errors,
  key_angle_deg,
});

/** Vidéo avec résultat : la vidéo prend l'exercice et la durée de son analyse. */
function withAnalysis(
  id: string,
  patient_id: string,
  uploaded_at: string,
  analysis: AnalysisResult,
  feedback: Feedback[] = catalogFeedback(analysis),
): VideoDetail {
  return {
    id,
    patient_id,
    exercise: analysis.exercise,
    status: analysis.status,
    uploaded_at,
    duration_s: analysis.duration_s,
    analysis,
    feedback,
    annotated_video_url: null,
    comments: [],
  };
}

/** Vidéo sans résultat (en attente ou en cours) : le backend ne renvoie ni analyse, ni feedback, ni commentaire. */
function withoutAnalysis(
  id: string,
  patient_id: string,
  exercise: Exercise,
  status: "pending" | "processing",
  uploaded_at: string,
  duration_s: number,
): VideoDetail {
  return {
    id,
    patient_id,
    exercise,
    status,
    uploaded_at,
    duration_s,
    analysis: null,
    feedback: [],
    annotated_video_url: null,
    comments: [],
  };
}

/**
 * Les 9 vidéos du mock. Chaque patient a plusieurs vidéos de dates différentes, dont un squat terminé, une
 * abduction du bras terminée, un échec et une analyse en cours ; Patient Un a aussi une vidéo en attente.
 */
export const mockVideos: readonly VideoDetail[] = [
  // --- Patient Un
  withoutAnalysis("1e4f7a2b-3c5d-4e6f-8a9b-0c1d2e3f4a5b", PATIENT_1, "squat", "pending", "2026-11-14T09:30:00Z", 24.5),
  withoutAnalysis(
    "2f5a8b3c-4d6e-4f7a-9b0c-1d2e3f4a5b6c",
    PATIENT_1,
    "squat",
    "processing",
    "2026-11-13T18:00:00Z",
    24.5,
  ),
  doneSquat, // exemple officiel C2, tel quel (2026-11-12)
  withAnalysis("3a6b9c4d-5e7f-4a8b-8c1d-2e3f4a5b6c7d", PATIENT_1, "2026-11-11T10:15:00Z", failedAnalysis, []),
  withAnalysis("4b7c0d5e-6f8a-4b9c-9d2e-3f4a5b6c7d8e", PATIENT_1, "2026-11-09T17:20:00Z", armDoneAnalysis),
  // --- Patient Deux
  withoutAnalysis(
    "5c8d1e6f-7a9b-4c0d-8e3f-4a5b6c7d8e9f",
    PATIENT_2,
    "arm_abduction",
    "processing",
    "2026-11-14T08:10:00Z",
    18.0,
  ),
  withAnalysis(
    "6d9e2f7a-8b0c-4d1e-9f4a-5b6c7d8e9f0a",
    PATIENT_2,
    "2026-11-12T09:00:00Z",
    doneAnalysis("squat", 20.0, [
      rep(1, 1.0, 3.6, 94.0),
      rep(2, 4.4, 7.1, 101.5, ["KNEES_INSIDE"]),
      rep(3, 8.0, 10.6, 96.0),
      rep(4, 11.5, 14.4, 131.0, ["SHALLOW_SQUAT", "LIFTED_HEELS"]),
    ]),
  ),
  // identifiant repris du chemin annotated_video de l'exemple du bras
  withAnalysis("2b6e1d4a-8c3f-4e7b-9a15-6f0d3c2e8b41", PATIENT_2, "2026-11-10T16:45:00Z", armDoneAnalysis),
  withAnalysis(
    "7e0f3a8b-9c1d-4e2f-8a5b-6c7d8e9f0a1b",
    PATIENT_2,
    "2026-11-08T11:00:00Z",
    failedAnalysisOf("squat", 15.5, {
      code: "LOW_VISIBILITY",
      detail: "Points clés du squat visibles sur 31 % des images seulement.",
    }),
    [],
  ),
];

/** Résultat « terminé » utilisé pour une vidéo envoyée en mode mock : celui de l'exemple officiel de l'exercice. */
export function doneTemplate(exercise: Exercise): VideoDetail {
  if (exercise === "squat") return structuredClone(doneSquat);
  return withAnalysis("", "", "", armDoneAnalysis);
}
