import { describe, expect, it } from "vitest";
import type { FailureCode } from "@/types/contracts";
import {
  FAILURE_MESSAGE,
  feedbackForRepetition,
  needsPolling,
  resolveMediaUrl,
  sortByMostRecent,
  summarize,
  summaryText,
} from "./results";

describe("needsPolling", () => {
  it("rafraîchit tant qu'une vidéo est pending ou processing", () => {
    expect(needsPolling([{ status: "done" }, { status: "pending" }])).toBe(true);
    expect(needsPolling([{ status: "processing" }])).toBe(true);
    expect(needsPolling([{ status: "done" }, { status: "failed" }])).toBe(false);
    expect(needsPolling([])).toBe(false);
    expect(needsPolling(null)).toBe(false);
  });
});

describe("sortByMostRecent", () => {
  it("trie de la plus récente à la plus ancienne sans modifier la liste d'origine", () => {
    const videos = [
      { id: "a", uploaded_at: "2026-11-11T10:15:00Z" },
      { id: "b", uploaded_at: "2026-11-14T09:30:00Z" },
      { id: "c", uploaded_at: "2026-11-12T14:03:00Z" },
    ];
    expect(sortByMostRecent(videos).map((v) => v.id)).toEqual(["b", "c", "a"]);
    expect(videos[0].id).toBe("a");
  });
});

describe("résumé", () => {
  it("compte les répétitions correctes et à corriger", () => {
    expect(summarize({ repetitions: 3, correct: 2 })).toEqual({ total: 3, correct: 2, toFix: 1 });
    expect(summaryText(summarize({ repetitions: 3, correct: 2 }))).toBe("3 répétitions : 2 correctes, 1 à corriger");
    expect(summaryText(summarize({ repetitions: 1, correct: 1 }))).toBe("1 répétition : 1 correcte, 0 à corriger");
    expect(summaryText(summarize({ repetitions: 0, correct: 0 }))).toBe("Aucune répétition détectée");
  });
});

describe("feedbackForRepetition", () => {
  const feedback = [
    { rep_index: 2, code: "SHALLOW_SQUAT", message_fr: "Pas assez profond.", advice_fr: "Descendez plus." },
    { rep_index: 3, code: "LIFTED_HEELS", message_fr: "Talons levés.", advice_fr: "Pied à plat." },
  ];

  it("associe le feedback par numéro de répétition ET code", () => {
    expect(feedbackForRepetition({ index: 2, errors: ["SHALLOW_SQUAT"] }, feedback)).toEqual([feedback[0]]);
    expect(feedbackForRepetition({ index: 1, errors: [] }, feedback)).toEqual([]);
  });

  it("donne un libellé de repli si le backend n'a pas fourni de message pour ce code", () => {
    const [fallback] = feedbackForRepetition({ index: 2, errors: ["LIFTED_HEELS"] }, feedback);
    expect(fallback).toMatchObject({ rep_index: 2, code: "LIFTED_HEELS" });
    expect(fallback.message_fr).toContain("à corriger");
  });
});

describe("FAILURE_MESSAGE", () => {
  it("couvre tous les codes d'échec de C4", () => {
    const codes: FailureCode[] = ["NO_PERSON_DETECTED", "LOW_VISIBILITY", "VIDEO_TOO_LONG", "UNSUPPORTED_FORMAT", "INTERNAL_ERROR"];
    for (const code of codes) expect(FAILURE_MESSAGE[code].advice.length).toBeGreaterThan(10);
  });
});

describe("resolveMediaUrl", () => {
  it("préfixe une adresse relative par l'adresse de l'API", () => {
    expect(resolveMediaUrl("/videos/x/annotated", "http://api.test")).toBe("http://api.test/videos/x/annotated");
    expect(resolveMediaUrl("videos/x", "http://api.test")).toBe("http://api.test/videos/x");
  });

  it("garde une adresse absolue (URL signée) et renvoie null sans vidéo ou sans API", () => {
    expect(resolveMediaUrl("https://stockage.test/v.mp4?token=1", "")).toBe("https://stockage.test/v.mp4?token=1");
    expect(resolveMediaUrl(null, "http://api.test")).toBeNull();
    expect(resolveMediaUrl("/videos/x", "")).toBeNull();
  });
});
