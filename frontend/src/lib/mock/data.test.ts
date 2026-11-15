// Les variantes du mock restent cohérentes avec les règles des contrats C2 et C4.
import { describe, expect, it } from "vitest";
import type { Status2 } from "@/types/contracts";
import { mockVideos, seed } from "./data";

const STATUSES: readonly Status2[] = ["pending", "processing", "done", "failed"];

describe("mockVideos", () => {
  it("couvre les 4 statuts pour Patient Un", () => {
    const patient1 = seed.users.find((u) => u.email === "patient1@demo.local");
    const statuses = mockVideos.filter((v) => v.patient_id === patient1?.id).map((v) => v.status);
    expect([...statuses].sort()).toEqual([...STATUSES].sort());
  });

  it("n'appartient qu'à des patients du seed, avec des identifiants uniques", () => {
    const patients = new Set(seed.users.filter((u) => u.role === "patient").map((u) => u.id));
    expect(mockVideos.every((v) => patients.has(v.patient_id))).toBe(true);
    expect(new Set(mockVideos.map((v) => v.id)).size).toBe(mockVideos.length);
  });

  it.each(mockVideos.map((v) => [v.status, v] as const))("vidéo %s conforme à C4", (status, video) => {
    expect(STATUSES).toContain(status);
    if (status === "pending" || status === "processing") {
      expect(video.analysis).toBeNull();
      expect(video.feedback).toEqual([]);
      return;
    }
    const analysis = video.analysis;
    expect(analysis?.status).toBe(status);
    expect(analysis?.exercise).toBe(video.exercise);
    if (status === "done") {
      expect(analysis?.failure ?? null).toBeNull();
      expect(analysis?.repetitions).toBe(analysis?.reps?.length);
      expect(analysis?.correct).toBe(analysis?.reps?.filter((r) => r.label === "correct").length);
    } else {
      expect(analysis?.failure?.code).toBeTruthy();
      expect(analysis?.reps ?? []).toEqual([]);
    }
    for (const f of video.feedback ?? []) {
      const rep = analysis?.reps?.find((r) => r.index === f.rep_index);
      expect(rep?.errors).toContain(f.code);
    }
  });
});
