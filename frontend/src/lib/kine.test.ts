import { afterEach, describe, expect, it, vi } from "vitest";
import type { UserOut, VideoOut } from "@/types/contracts";
import { initials } from "./format";
import { defaultPatientId, patientSubtitle, secondaryLine, summarizePatients, videosOfPatient } from "./kine";
import { errorSummary, isFinal } from "./results";
import { markSeen, newVideoIds, readSeen, subscribeSeen } from "./seen-videos";
import { createCache, createLimiter } from "./video-details";

const patient = (id: string, full_name: string): UserOut => ({ id, email: `${id}@demo.local`, full_name, role: "patient", active: true });
const video = (id: string, patient_id: string, status: VideoOut["status"], uploaded_at = "2026-11-12T14:03:00Z"): VideoOut => ({
  id,
  patient_id,
  exercise: "squat",
  status,
  uploaded_at,
  duration_s: 20,
});

const A = patient("a", "Patient A");
const B = patient("b", "Patient B");
const videos = [video("v1", "a", "done"), video("v2", "b", "failed"), video("v3", "a", "processing"), video("v4", "a", "failed")];

describe("seen-videos (nouvelles vidéos)", () => {
  afterEach(() => vi.restoreAllMocks());

  it("une vidéo terminée (done ou failed) jamais vue est nouvelle ; pending et processing ne le sont jamais", () => {
    expect(newVideoIds(videos.filter((v) => v.patient_id === "a"), undefined)).toEqual(new Set(["v1", "v4"]));
    expect(newVideoIds(videos.filter((v) => v.patient_id === "a"), ["v1"])).toEqual(new Set(["v4"]));
  });

  it("retient les vidéos vues par kiné et par patient, et prévient les abonnés seulement si quelque chose change", () => {
    const listener = vi.fn();
    const unsubscribe = subscribeSeen(listener);
    markSeen("kine-1", "a", ["v1"]);
    markSeen("kine-1", "a", ["v1"]); // déjà vue : pas d'écriture
    markSeen("kine-1", "b", ["v2"]);
    unsubscribe();
    expect(listener).toHaveBeenCalledTimes(2);
    expect(readSeen("kine-1")).toEqual({ a: ["v1"], b: ["v2"] });
    expect(readSeen("kine-2")).toEqual({}); // un autre kiné ne partage rien
    expect(readSeen("kine-1")).toBe(readSeen("kine-1")); // même objet tant que rien ne change
  });
});

describe("kine", () => {
  it("regroupe les vidéos par patient avec nouvelles vidéos et analyses en cours", () => {
    const [a, b] = summarizePatients([A, B], videos, { a: ["v1"] });
    expect(a.videos.map((v) => v.id)).toEqual(["v1", "v3", "v4"]);
    expect(a.newIds).toEqual(new Set(["v4"]));
    expect(a.running).toBe(1);
    expect(b.newIds).toEqual(new Set(["v2"]));
    expect(videosOfPatient(videos, "c")).toEqual([]);
  });

  it("montre d'abord le patient qui a des nouvelles vidéos, sinon le premier, sinon personne", () => {
    const seenAll = { a: ["v1", "v4"] };
    expect(defaultPatientId(summarizePatients([A, B], videos, seenAll))).toBe("b");
    expect(defaultPatientId(summarizePatients([A, B], videos, { a: ["v1", "v4"], b: ["v2"] }))).toBe("a");
    expect(defaultPatientId([])).toBeNull();
  });

  it("ligne secondaire : dernière vidéo, sinon l'e-mail (pas de donnée inventée)", () => {
    expect(secondaryLine({ patient: A, videos: [video("v1", "a", "done", "2026-11-12T14:03:00Z")] })).toMatch(
      /^Dernière vidéo : Squat, 12 nov\. 2026$/,
    );
    expect(secondaryLine({ patient: A, videos: [] })).toBe("a@demo.local");
  });

  it("sous-titre accordé en nombre", () => {
    expect(patientSubtitle({ videos: videos.slice(0, 1), newIds: new Set(["v1"]), running: 0 })).toBe(
      "1 vidéo · 1 nouvelle vidéo analysée",
    );
    expect(patientSubtitle({ videos, newIds: new Set(["v1", "v2"]), running: 2 })).toBe(
      "4 vidéos · 2 nouvelles vidéos analysées · 2 analyses en cours",
    );
  });

  it("initiales", () => {
    expect(initials("Patient Un")).toBe("PU");
    expect(initials("Kiné")).toBe("K");
    expect(initials("  Jean  Paul Martin ")).toBe("JM");
    expect(initials("")).toBe("?");
  });
});

describe("errorSummary", () => {
  const feedback = [{ rep_index: 2, code: "SHALLOW_SQUAT", message_fr: "Pas assez profond.", advice_fr: "" }];

  it("regroupe les erreurs par code, les plus fréquentes d'abord, avec le message du feedback", () => {
    const reps = [{ errors: ["SHALLOW_SQUAT"] }, { errors: [] }, { errors: ["SHALLOW_SQUAT", "LIFTED_HEELS"] }];
    expect(errorSummary(reps, feedback)).toEqual([
      { code: "SHALLOW_SQUAT", label: "Pas assez profond.", count: 2 },
      { code: "LIFTED_HEELS", label: "Erreur détectée (LIFTED_HEELS)", count: 1 },
    ]);
    expect(errorSummary([{ errors: [] }], feedback)).toEqual([]);
  });

  it("isFinal", () => {
    expect(["pending", "processing", "done", "failed"].map((s) => isFinal(s as VideoOut["status"]))).toEqual([false, false, true, true]);
  });
});

describe("chargement des résumés", () => {
  it("n'exécute jamais plus de N requêtes à la fois et les termine toutes", async () => {
    const limit = createLimiter(2);
    let active = 0;
    let peak = 0;
    const job = (value: number) => async () => {
      active++;
      peak = Math.max(peak, active);
      await new Promise((r) => setTimeout(r, 5));
      active--;
      return value;
    };
    const results = await Promise.all([1, 2, 3, 4, 5].map((n) => limit(job(n))));
    expect(results).toEqual([1, 2, 3, 4, 5]);
    expect(peak).toBe(2);
  });

  it("met en cache par clé et réessaie après un échec", async () => {
    const load = vi.fn<(id: string) => Promise<string>>().mockRejectedValueOnce(new Error("réseau")).mockResolvedValue("ok");
    const cache = createCache(load);
    await expect(cache.get("k", "v1")).rejects.toThrow("réseau");
    await Promise.resolve(); // laisse le cache retirer la promesse en échec
    expect(await cache.get("k", "v1")).toBe("ok");
    expect(await cache.get("k", "v1")).toBe("ok");
    expect(load).toHaveBeenCalledTimes(2);
  });
});
