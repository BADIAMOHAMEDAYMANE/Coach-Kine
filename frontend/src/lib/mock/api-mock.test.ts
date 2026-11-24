import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { ApiRequestError } from "../api-error";
import { demoAccounts, mockApi, mockSettings } from "./api-mock";
import { clearUploads } from "./uploads";

const PATIENT_1 = "mock-3b2e7c10-5f4a-4c1d-8e9b-a1b2c3d4e5f6";
const PATIENT_2 = "mock-5c6d7e8f-9a0b-4c1d-9e2f-3a4b5c6d7e8f";
const KINE = "mock-9d8c7b6a-5e4f-4a3b-8c2d-1e0f9a8b7c6d";
const ADMIN = "mock-0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d";

let clock = Date.parse("2026-11-14T12:00:00Z");

beforeEach(() => {
  Object.assign(mockSettings, { delayMs: 0, uploadMs: 0, now: () => clock });
  clearUploads();
});

afterEach(() => clearUploads());

async function rejection(promise: Promise<unknown>): Promise<ApiRequestError> {
  const error = await promise.then(
    () => null,
    (e: unknown) => e,
  );
  expect(error).toBeInstanceOf(ApiRequestError);
  return error as ApiRequestError;
}

describe("login", () => {
  it.each(demoAccounts())("connecte $email avec le rôle $role", async ({ email, password, role }) => {
    const token = await mockApi.login({ email, password });
    expect(token).toMatchObject({ token_type: "bearer", role });
    expect((await mockApi.getMe(token.access_token)).email).toBe(email);
  });

  it("refuse un mauvais mot de passe avec un 401 INVALID_CREDENTIALS", async () => {
    const error = await rejection(mockApi.login({ email: "patient1@demo.local", password: "mauvais-mdp" }));
    expect(error).toMatchObject({ code: "INVALID_CREDENTIALS", status: 401 });
  });

  it("répond 401 sans jeton valide", async () => {
    expect((await rejection(mockApi.listVideos(null))).status).toBe(401);
    expect((await rejection(mockApi.getMe("faux-jeton"))).status).toBe(401);
  });
});

describe("vidéos", () => {
  it("un patient ne voit que ses vidéos, dans les 4 états pour Patient Un", async () => {
    const mine = await mockApi.listVideos(PATIENT_1);
    expect(new Set(mine.map((v) => v.status))).toEqual(new Set(["pending", "processing", "done", "failed"]));
    const other = await mockApi.listVideos(PATIENT_2);
    expect(other.every((v) => v.patient_id !== mine[0].patient_id)).toBe(true);
  });

  it("le kiné voit les vidéos de ses deux patients ; l'admin n'en voit aucune", async () => {
    const videos = await mockApi.listVideos(KINE);
    expect(videos).toHaveLength(9);
    expect(new Set(videos.map((v) => v.patient_id)).size).toBe(2);
    expect((await rejection(mockApi.listVideos(ADMIN))).code).toBe("FORBIDDEN");
  });

  it("détail : analyse et feedback pour done, failure pour failed, rien pour pending", async () => {
    const list = await mockApi.listVideos(PATIENT_1);
    const byStatus = (s: string) => list.find((v) => v.status === s)?.id ?? "";
    const done = await mockApi.getVideo(PATIENT_1, byStatus("done"));
    expect(done.analysis?.repetitions).toBe(3);
    expect(done.feedback?.[0]).toMatchObject({ rep_index: 2, code: "SHALLOW_SQUAT" });
    const failed = await mockApi.getVideo(PATIENT_1, byStatus("failed"));
    expect(failed.analysis?.failure?.code).toBe("NO_PERSON_DETECTED");
    expect((await mockApi.getVideo(PATIENT_1, byStatus("pending"))).analysis).toBeNull();
  });

  it("refuse la vidéo d'un autre patient (404)", async () => {
    const [other] = await mockApi.listVideos(PATIENT_2);
    expect((await rejection(mockApi.getVideo(PATIENT_1, other.id))).status).toBe(404);
  });

  it("trie de la plus récente à la plus ancienne, comme l'API", async () => {
    const dates = (await mockApi.listVideos(KINE)).map((v) => Date.parse(v.uploaded_at));
    expect(dates).toEqual([...dates].sort((a, b) => b - a));
  });

  it("renvoie des copies : modifier une réponse ne change pas le mock", async () => {
    const [first] = await mockApi.listVideos(PATIENT_1);
    first.status = "failed";
    expect((await mockApi.listVideos(PATIENT_1))[0].status).not.toBe("failed");
  });
});

describe("listPatients", () => {
  it("le kiné reçoit ses deux patients, par ordre alphabétique, sans mot de passe", async () => {
    const patients = await mockApi.listPatients(KINE);
    expect(patients.map((p) => p.email)).toEqual(["patient2@demo.local", "patient1@demo.local"]);
    expect(patients.every((p) => p.role === "patient" && !("password" in p))).toBe(true);
  });

  it("refuse les autres rôles (403) et l'absence de session (401)", async () => {
    expect((await rejection(mockApi.listPatients(PATIENT_1))).code).toBe("FORBIDDEN");
    expect((await rejection(mockApi.listPatients(ADMIN))).code).toBe("FORBIDDEN");
    expect((await rejection(mockApi.listPatients(null))).status).toBe(401);
  });
});

describe("uploadVideo", () => {
  const file = new File(["x"], "squat.mp4", { type: "video/mp4" });

  it("ajoute une vidéo pending qui passe ensuite en cours puis terminée", async () => {
    const progress: number[] = [];
    const video = await mockApi.uploadVideo(PATIENT_1, file, "squat", { onProgress: (f) => progress.push(f), durationS: 12 });
    expect(video).toMatchObject({ status: "pending", exercise: "squat", duration_s: 12 });
    expect(progress.at(-1)).toBe(1);
    expect((await mockApi.listVideos(PATIENT_1)).map((v) => v.id)).toContain(video.id);
    expect((await mockApi.listVideos(KINE)).map((v) => v.id)).toContain(video.id); // visible par son kiné

    clock += mockSettings.processingAfterMs;
    expect((await mockApi.getVideo(PATIENT_1, video.id)).status).toBe("processing");
    clock += mockSettings.doneAfterMs;
    const done = await mockApi.getVideo(PATIENT_1, video.id);
    expect(done).toMatchObject({ id: video.id, status: "done", comments: [] });
    expect(done.analysis?.exercise).toBe("squat");
  });

  it("refuse l'envoi par un kiné et respecte l'annulation", async () => {
    expect((await rejection(mockApi.uploadVideo(KINE, file, "squat"))).code).toBe("FORBIDDEN");
    const controller = new AbortController();
    controller.abort();
    const error = await rejection(mockApi.uploadVideo(PATIENT_1, file, "squat", { signal: controller.signal }));
    expect(error.code).toBe("ABORTED");
  });
});
