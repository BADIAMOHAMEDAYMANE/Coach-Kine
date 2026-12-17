// Règles de la refonte v0.2 : silhouette schématique, séances, semaine, matrice des erreurs, admin, navigation.
import { describe, expect, it } from "vitest";
import catalogsJson from "@/mocks/catalogs.json";
import type { Feedback, Repetition, VideoDetail } from "@/types/contracts";
import { kineRows, kinesWithVideos, weeklyChange } from "./admin";
import { formatDay, formatDayLong, formatTime } from "./format";
import { usageStats } from "./mock/data";
import { isActive, NAV } from "./navigation";
import { DEFAULT_ANGLE, flaggedParts, PART_BY_CODE, poseFor } from "./pose";
import { stepValue } from "./program";
import {
  adviceChips,
  adviceLine,
  amplitude,
  errorLabel,
  errorMatrix,
  sessionSummary,
  shortLabel,
  weekBounds,
  weekProgress,
} from "./sessions";

const rep = (index: number, errors: string[] = [], key_angle_deg: number | null = 95): Repetition => ({
  index,
  start_s: index * 4,
  end_s: index * 4 + 3,
  label: errors.length ? "incorrect" : "correct",
  errors,
  key_angle_deg,
});
const fb = (rep_index: number, code: string, message_fr: string, advice_fr: string): Feedback => ({
  rep_index,
  code,
  message_fr,
  advice_fr,
});

describe("silhouette schématique (codes C5)", () => {
  it("chaque code des catalogues C5 désigne une partie du corps", () => {
    const codes = (catalogsJson as { code: string }[]).map((c) => c.code);
    expect(codes.length).toBeGreaterThan(0);
    for (const code of codes) expect(PART_BY_CODE[code], code).toBeDefined();
  });

  it("surligne les parties des codes connus et ignore les autres", () => {
    expect([...flaggedParts(["SHALLOW_SQUAT", "LIFTED_HEELS", "CODE_INCONNU"])]).toEqual(["hips", "feet"]);
    expect(flaggedParts([]).size).toBe(0);
  });

  it("dessine la même pose pour les mêmes données (rendu serveur = navigateur) et une pose par défaut sans angle", () => {
    expect(poseFor("squat", 128, ["SHALLOW_SQUAT"])).toEqual(poseFor("squat", 128, ["SHALLOW_SQUAT"]));
    expect(poseFor("arm_abduction", null)).toEqual(poseFor("arm_abduction", DEFAULT_ANGLE.arm_abduction));
    // Squat plus profond : hanche plus basse (y plus grand dans le SVG)
    const hip = (angle: number) => poseFor("squat", angle).anchors.hips?.[1] ?? 0;
    expect(hip(90)).toBeGreaterThan(hip(150));
  });
});

describe("séances", () => {
  it("place l'angle clé sur une échelle neutre, sans objectif", () => {
    expect(amplitude("squat", 180)).toBe(0);
    expect(amplitude("squat", 60)).toBe(1);
    expect(amplitude("squat", 120)).toBeCloseTo(0.5);
    expect(amplitude("arm_abduction", 90)).toBe(0.5);
    expect(amplitude("arm_abduction", null)).toBeNull();
  });

  it("libellés tirés du feedback, repli sans invention", () => {
    expect(shortLabel("Le squat n'est pas assez profond.")).toBe("Le squat n'est pas assez profond");
    const feedback = [fb(2, "SHALLOW_SQUAT", "Le squat n'est pas assez profond.", "Descendez plus bas.")];
    expect(errorLabel("SHALLOW_SQUAT", feedback)).toBe("Le squat n'est pas assez profond");
    expect(errorLabel("KNEES_INSIDE", feedback)).toBe("Erreur détectée (KNEES_INSIDE)");
  });

  it("puces de conseil : advice_fr du feedback et répétitions concernées ; rien sans feedback", () => {
    const reps = [rep(1), rep(2, ["SHALLOW_SQUAT"]), rep(3, ["SHALLOW_SQUAT", "KNEES_INSIDE"])];
    const feedback = [
      fb(2, "SHALLOW_SQUAT", "Le squat n'est pas assez profond.", "Descendez plus bas."),
      fb(3, "SHALLOW_SQUAT", "Le squat n'est pas assez profond.", "Descendez plus bas."),
    ];
    const chips = adviceChips(reps, feedback);
    expect(chips).toEqual([
      { code: "SHALLOW_SQUAT", label: "Le squat n'est pas assez profond", advice: "Descendez plus bas.", reps: [2, 3] },
    ]);
    expect(adviceLine(chips[0])).toBe("Répétitions 2, 3 : Descendez plus bas.");
    expect(adviceLine({ ...chips[0], reps: [2] })).toBe("Répétition 2 : Descendez plus bas.");
  });

  it("résumé de la séance", () => {
    expect(sessionSummary(2, 3)).toBe("2 répétitions correctes sur 3, 1 à reprendre.");
    expect(sessionSummary(1, 4)).toBe("1 répétition correcte sur 4, 3 à reprendre.");
    expect(sessionSummary(3, 3)).toMatch(/Les 3 répétitions sont correctes/);
    expect(sessionSummary(0, 0)).toMatch(/Aucune répétition/);
  });
});

describe("Cette semaine (lundi → dimanche, heure locale)", () => {
  it("la semaine commence le lundi à 0 h", () => {
    const { start, end } = weekBounds(new Date(2026, 10, 12, 15)); // jeudi 12 novembre 2026
    expect([start.getDay(), start.getDate(), start.getHours()]).toEqual([1, 9, 0]);
    expect(end.getDate()).toBe(16);
    expect(weekBounds(new Date(2026, 10, 15, 23)).start.getDate()).toBe(9); // dimanche : même semaine
    expect(weekBounds(new Date(2026, 10, 16, 0)).start.getDate()).toBe(16); // lundi : nouvelle semaine
  });

  it("compte les vidéos de l'exercice envoyées cette semaine, comparées à frequency_per_week", () => {
    const now = new Date(2026, 10, 12, 15);
    const at = (d: number, h = 10) => new Date(2026, 10, d, h).toISOString();
    const videos = [
      { exercise: "squat" as const, uploaded_at: at(9, 0) },
      { exercise: "squat" as const, uploaded_at: at(12) },
      { exercise: "arm_abduction" as const, uploaded_at: at(11) },
      { exercise: "squat" as const, uploaded_at: at(8, 23) }, // dimanche précédent
    ];
    const item = { exercise: "squat" as const, sets: 3, reps: 10, frequency_per_week: 3 };
    expect(weekProgress(videos, item, now)).toEqual({ done: 2, target: 3, reached: false });
    expect(weekProgress(videos, { ...item, frequency_per_week: 2 }, now).reached).toBe(true);
  });
});

describe("erreurs au fil des séances", () => {
  const detail = (id: string, day: number, reps: Repetition[], feedback: Feedback[] = []): VideoDetail => ({
    id,
    patient_id: "p",
    exercise: "squat",
    status: "done",
    uploaded_at: new Date(Date.UTC(2026, 10, day)).toISOString(),
    analysis: {
      schema_version: "1.0",
      exercise: "squat",
      status: "done",
      fps: 30,
      duration_s: 20,
      repetitions: reps.length,
      correct: reps.filter((r) => r.label === "correct").length,
      reps,
    },
    feedback,
    comments: [],
  });

  it("compte les répétitions par code, de la plus ancienne vidéo à la plus récente, 5 au plus", () => {
    const shallow = fb(1, "SHALLOW_SQUAT", "Le squat n'est pas assez profond.", "x");
    const details = [
      detail("c", 12, [rep(1, ["SHALLOW_SQUAT"]), rep(2, ["KNEES_INSIDE"])], [shallow]),
      detail("a", 7, [rep(1, ["SHALLOW_SQUAT"]), rep(2, ["SHALLOW_SQUAT"])], [shallow]),
      { ...detail("f", 10, []), status: "failed" as const },
    ];
    const matrix = errorMatrix(details);
    expect(matrix.columns.map((c) => c.id)).toEqual(["a", "c"]);
    expect(matrix.rows).toEqual([
      { code: "SHALLOW_SQUAT", label: "Le squat n'est pas assez profond" },
      { code: "KNEES_INSIDE", label: "Erreur détectée (KNEES_INSIDE)" },
    ]);
    expect(matrix.columns[0].counts).toEqual({ SHALLOW_SQUAT: 2 });
    const many = Array.from({ length: 7 }, (_, i) => detail(`v${i}`, i + 1, [rep(1)]));
    expect(errorMatrix(many).columns.map((c) => c.id)).toEqual(["v2", "v3", "v4", "v5", "v6"]);
  });
});

describe("admin (UsageStats seulement)", () => {
  it("évolution sur une semaine, kinés actifs, kinés numérotés sans nom", () => {
    const week = (videos: number) => ({ week_start: "2026-11-09", videos, minutes_analyzed: 1 });
    expect(weeklyChange([week(5), week(7)])).toBe(40);
    expect(weeklyChange([week(7)])).toBeNull();
    expect(weeklyChange([week(0), week(3)])).toBeNull();
    const byKine = [
      { kine_id: "b", patients: 1, videos: 0 },
      { kine_id: "a", patients: 3, videos: 9 },
    ];
    expect(kinesWithVideos(byKine)).toBe(1);
    expect(kineRows(byKine).map((k) => [k.label, k.kine_id])).toEqual([
      ["Kiné 1", "a"],
      ["Kiné 2", "b"],
    ]);
  });

  it("le mock enrichi reste cohérent : totaux = somme des semaines, période = première semaine", () => {
    const weeks = usageStats.by_week ?? [];
    expect(weeks.length).toBe(4);
    expect(usageStats.videos_uploaded).toBe(weeks.reduce((n, w) => n + w.videos, 0));
    expect(usageStats.period_start).toBe(weeks[0].week_start);
    expect(usageStats.minutes_analyzed).toBeCloseTo(
      weeks.reduce((n, w) => n + w.minutes_analyzed, 0),
      5,
    );
  });
});

describe("navigation et formats", () => {
  it("l'entrée racine n'est active que sur sa propre page", () => {
    const items = NAV.patient;
    expect(isActive("/patient", "/patient", items)).toBe(true);
    expect(isActive("/patient/programme", "/patient", items)).toBe(false);
    expect(isActive("/patient/programme", "/patient/programme", items)).toBe(true);
    expect(isActive("/patient/videos/abc", "/patient", items)).toBe(true);
    expect(isActive("/kine/patients/1", "/kine", NAV.kine)).toBe(true);
  });

  it("boutons − / + bornés par le contrat", () => {
    expect(stepValue("3", 1, 1, 10)).toBe("4");
    expect(stepValue("10", 1, 1, 10)).toBe("10");
    expect(stepValue("1", -1, 1, 10)).toBe("1");
    expect(stepValue("", 1, 1, 10)).toBe("1");
    expect(stepValue("abc", -1, 1, 10)).toBe("1");
  });

  it("dates : jour du calendrier sans décalage, jour long, heure", () => {
    expect(formatDay("2026-10-19")).toBe("19 octobre");
    expect(formatDay("2026-11-15", true)).toBe("15 novembre 2026");
    expect(formatDay("pas-une-date")).toBe("pas-une-date");
    expect(formatDayLong(new Date(2026, 10, 12, 12).toISOString())).toBe("jeudi 12 novembre");
    expect(formatTime(new Date(2026, 10, 12, 17, 42).toISOString())).toBe("17 h 42");
  });
});
