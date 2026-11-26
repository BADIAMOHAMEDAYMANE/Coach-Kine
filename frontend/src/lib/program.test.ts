import { describe, expect, it } from "vitest";
import { ApiRequestError, CLIENT_ERROR } from "./api-error";
import { commentErrorMessage, commentLength, commentProblem, mergeComments } from "./comments";
import { COMMENT_LIMITS, PROGRAM_LIMITS } from "./contract-limits";
import {
  describeItem,
  draftKey,
  draftToItems,
  emptyRow,
  fieldError,
  missingExercises,
  programErrorMessage,
  programItemProblem,
  rowErrors,
  toDraft,
} from "./program";

describe("bornes du contrat (lues dans le schéma C2)", () => {
  it("correspondent à ProgramItem et CommentIn de contracts/coach_contracts/api.py", () => {
    expect(PROGRAM_LIMITS).toEqual({
      sets: { min: 1, max: 10 },
      reps: { min: 1, max: 50 },
      frequency_per_week: { min: 1, max: 14 },
    });
    expect(COMMENT_LIMITS).toEqual({ min: 1, max: 2000 });
  });
});

describe("commentaires", () => {
  it("compte les caractères comme l'API et refuse les espaces seuls ou plus de 2000 caractères", () => {
    expect(commentLength("\u{1F44D}é")).toBe(2);
    expect(commentProblem("   \n ")).toMatch(/Écrivez/);
    expect(commentProblem("a".repeat(2001))).toMatch(/raccourcissez-le de 1/);
    expect(commentProblem(`  ${"a".repeat(2000)}  `)).toBeNull(); // le texte envoyé est sans espaces autour
  });

  it("fusionne sans doublon, du plus ancien au plus récent", () => {
    const c = (id: string, at: string) => ({ id, video_id: "v", kine_id: "k", text: id, created_at: at });
    const merged = mergeComments(
      [c("b", "2026-11-12T10:00:00Z")],
      [c("a", "2026-11-11T10:00:00Z"), c("b", "2026-11-12T10:00:00Z")],
    );
    expect(merged.map((m) => m.id)).toEqual(["a", "b"]);
  });

  it("traduit les erreurs de l'API", () => {
    expect(commentErrorMessage(new ApiRequestError("FORBIDDEN", "x", 403))).toMatch(/vos patients/);
    expect(commentErrorMessage(new ApiRequestError("VALIDATION_ERROR", "text trop long", 422))).toMatch(/text trop long/);
    expect(commentErrorMessage(new ApiRequestError(CLIENT_ERROR.NETWORK, "x"))).toMatch(/ne répond pas/);
  });
});

describe("programme", () => {
  const valid = { exercise: "squat" as const, sets: "3", reps: "10", frequency_per_week: "3", instructions: " Dos droit. " };

  it("valide chaque champ avec les bornes du contrat", () => {
    expect(fieldError("sets", "")).toBe("Obligatoire : de 1 à 10 séries.");
    expect(fieldError("sets", "11")).toBe("De 1 à 10 séries.");
    expect(fieldError("reps", "2,5")).toBe("Nombre entier attendu : de 1 à 50 répétitions.");
    expect(fieldError("frequency_per_week", "15")).toBe("De 1 à 14 fois par semaine.");
    expect(fieldError("frequency_per_week", " 14 ")).toBeNull();
    expect(rowErrors(emptyRow("squat"))).toHaveProperty("sets");
  });

  it("transforme le brouillon en liste PUT, ou null s'il est invalide", () => {
    expect(draftToItems([valid])).toEqual([
      { exercise: "squat", sets: 3, reps: 10, frequency_per_week: 3, instructions: "Dos droit." },
    ]);
    expect(draftToItems([{ ...valid, reps: "0" }])).toBeNull();
    expect(draftToItems([])).toEqual([]);
  });

  it("aller-retour Program → brouillon, comparaison sans espaces superflus, exercices manquants", () => {
    const items = draftToItems([valid]) ?? [];
    expect(draftKey(toDraft(items))).toBe(draftKey([valid]));
    expect(missingExercises(toDraft(items))).toEqual(["arm_abduction"]);
    expect(missingExercises([])).toEqual(["squat", "arm_abduction"]);
  });

  it("valide un élément reçu (mock) et le décrit en français", () => {
    const item = { exercise: "squat" as const, sets: 1, reps: 10, frequency_per_week: 3 };
    expect(programItemProblem(item)).toBeNull();
    expect(programItemProblem({ ...item, reps: 51 })).toMatch(/reps/);
    expect(describeItem(item)).toBe("1 série × 10 répétitions, 3 fois par semaine");
    expect(programErrorMessage(new ApiRequestError("NOT_FOUND", "x", 404))).toMatch(/introuvable/);
  });
});
