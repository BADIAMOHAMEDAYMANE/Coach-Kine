// Les vidéos du mock restent cohérentes avec les règles des contrats C2, C4 et C5.
import { describe, expect, it } from "vitest";
import type { Status2 } from "@/types/contracts";
import { catalog, catalogFeedback, doneTemplate, mockVideos, seed } from "./data";

const STATUSES: readonly Status2[] = ["pending", "processing", "done", "failed"];
const patients = seed.users.filter((u) => u.role === "patient");

describe("mockVideos", () => {
  it("couvre les 4 statuts pour Patient Un", () => {
    const patient1 = patients.find((u) => u.email === "patient1@demo.local");
    const statuses = new Set(mockVideos.filter((v) => v.patient_id === patient1?.id).map((v) => v.status));
    expect(statuses).toEqual(new Set(STATUSES));
  });

  it.each(patients.map((p) => [p.email, p.id] as const))(
    "%s : plusieurs dates, un squat et une abduction terminés, un échec, une analyse en cours",
    (_email, id) => {
      const videos = mockVideos.filter((v) => v.patient_id === id);
      expect(new Set(videos.map((v) => v.uploaded_at)).size).toBe(videos.length);
      const done = videos.filter((v) => v.status === "done").map((v) => v.exercise);
      expect(done).toContain("squat");
      expect(done).toContain("arm_abduction");
      expect(videos.some((v) => v.status === "failed")).toBe(true);
      expect(videos.some((v) => v.status === "processing")).toBe(true);
    },
  );

  it("n'appartient qu'à des patients du seed, avec des identifiants uniques", () => {
    const ids = new Set(patients.map((u) => u.id));
    expect(mockVideos.every((v) => ids.has(v.patient_id))).toBe(true);
    expect(new Set(mockVideos.map((v) => v.id)).size).toBe(mockVideos.length);
  });

  it.each(mockVideos.map((v) => [v.status, v.id, v] as const))("vidéo %s (%s) conforme à C4 et C5", (status, _id, video) => {
    expect(STATUSES).toContain(status);
    if (status === "pending" || status === "processing") {
      expect(video.analysis).toBeNull();
      expect(video.feedback).toEqual([]);
      return;
    }
    const analysis = video.analysis;
    expect(analysis?.status).toBe(status);
    expect(analysis?.exercise).toBe(video.exercise);
    expect(analysis?.duration_s).toBe(video.duration_s);
    if (status === "done") {
      expect(analysis?.failure ?? null).toBeNull();
      expect(analysis?.repetitions).toBe(analysis?.reps?.length);
      expect(analysis?.correct).toBe(analysis?.reps?.filter((r) => r.label === "correct").length);
      for (const r of analysis?.reps ?? []) {
        expect(r.end_s).toBeGreaterThan(r.start_s);
        expect(r.label === "incorrect").toBe((r.errors ?? []).length > 0);
        // codes uniquement du catalogue C5 de l'exercice
        for (const code of r.errors ?? [])
          expect(catalog.some((c) => c.exercise === video.exercise && c.code === code)).toBe(true);
      }
    } else {
      expect(analysis?.failure?.code).toBeTruthy();
      expect(analysis?.reps ?? []).toEqual([]);
      expect(analysis?.repetitions).toBe(0);
    }
    for (const f of video.feedback ?? []) {
      const rep = analysis?.reps?.find((r) => r.index === f.rep_index);
      expect(rep?.errors).toContain(f.code);
      expect(catalog.find((c) => c.exercise === video.exercise && c.code === f.code)?.message_fr).toBe(f.message_fr);
    }
  });
});

describe("catalogFeedback", () => {
  it("donne un message du catalogue par code d'erreur de chaque répétition", () => {
    const arm = mockVideos.find((v) => v.exercise === "arm_abduction" && v.status === "done");
    const feedback = catalogFeedback(arm?.analysis ?? { exercise: "arm_abduction", reps: [] });
    expect(feedback.map((f) => [f.rep_index, f.code])).toEqual([
      [2, "LOW_ABDUCTION"],
      [4, "ELEVATED_SHOULDER"],
      [4, "HEAD_TO_SIDE"],
    ]);
  });

  it("donne le résultat de l'exemple officiel de chaque exercice pour une vidéo envoyée", () => {
    expect(doneTemplate("squat").analysis?.exercise).toBe("squat");
    expect(doneTemplate("arm_abduction").feedback).toHaveLength(3);
  });
});
