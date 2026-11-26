import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { ApiRequestError } from "../api-error";
import { demoAccounts, mockApi, mockSettings } from "./api-mock";
import { clearMockState } from "./state";

const PATIENT_1 = "mock-3b2e7c10-5f4a-4c1d-8e9b-a1b2c3d4e5f6";
const PATIENT_2 = "mock-5c6d7e8f-9a0b-4c1d-9e2f-3a4b5c6d7e8f";
const KINE = "mock-9d8c7b6a-5e4f-4a3b-8c2d-1e0f9a8b7c6d";
const ADMIN = "mock-0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d";

let clock = Date.parse("2026-11-14T12:00:00Z");

beforeEach(() => {
  Object.assign(mockSettings, { delayMs: 0, uploadMs: 0, now: () => clock });
  clearMockState();
});

afterEach(() => clearMockState());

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

  it("refuse un exercice hors du programme (409 EXERCISE_NOT_IN_PROGRAM), comme l'API (M4.11)", async () => {
    const error = await rejection(mockApi.uploadVideo(PATIENT_1, file, "arm_abduction"));
    expect(error).toMatchObject({ code: "EXERCISE_NOT_IN_PROGRAM", status: 409 });
    await mockApi.updatePatientProgram(KINE, PATIENT_1.slice(5), [
      { exercise: "arm_abduction", sets: 2, reps: 8, frequency_per_week: 3 },
    ]);
    await expect(mockApi.uploadVideo(PATIENT_1, file, "arm_abduction")).resolves.toMatchObject({ status: "pending" });
  });

  it("refuse l'envoi par un kiné et respecte l'annulation", async () => {
    expect((await rejection(mockApi.uploadVideo(KINE, file, "squat"))).code).toBe("FORBIDDEN");
    const controller = new AbortController();
    controller.abort();
    const error = await rejection(mockApi.uploadVideo(PATIENT_1, file, "squat", { signal: controller.signal }));
    expect(error.code).toBe("ABORTED");
  });
});

describe("addComment", () => {
  const doneVideo = async () => (await mockApi.listVideos(PATIENT_1)).find((v) => v.status === "done")?.id ?? "";

  it("le kiné commente une vidéo de son patient : le patient voit le commentaire, pas l'autre patient", async () => {
    const id = await doneVideo();
    const before = (await mockApi.getVideo(PATIENT_1, id)).comments ?? [];
    const comment = await mockApi.addComment(KINE, id, { text: "Descendez un peu plus bas." });
    expect(comment).toMatchObject({ video_id: id, kine_id: KINE.slice(5), text: "Descendez un peu plus bas." });
    const after = (await mockApi.getVideo(PATIENT_1, id)).comments ?? [];
    expect(after).toHaveLength(before.length + 1);
    expect(after.at(-1)).toEqual(comment);
    expect((await rejection(mockApi.getVideo(PATIENT_2, id))).status).toBe(404);
  });

  it("refuse un texte vide ou de plus de 2000 caractères (422), accepte 2000 émojis", async () => {
    const id = await doneVideo();
    expect((await rejection(mockApi.addComment(KINE, id, { text: "" }))).code).toBe("VALIDATION_ERROR");
    expect((await rejection(mockApi.addComment(KINE, id, { text: "a".repeat(2001) }))).status).toBe(422);
    await expect(mockApi.addComment(KINE, id, { text: "\u{1F44D}".repeat(2000) })).resolves.toMatchObject({ video_id: id });
  });

  it("refuse les autres rôles (403), une vidéo inconnue (404) et l'absence de session (401)", async () => {
    const id = await doneVideo();
    expect((await rejection(mockApi.addComment(PATIENT_1, id, { text: "Bravo" }))).code).toBe("FORBIDDEN");
    expect((await rejection(mockApi.addComment(ADMIN, id, { text: "Bravo" }))).code).toBe("FORBIDDEN");
    expect((await rejection(mockApi.addComment(KINE, "inconnue", { text: "Bravo" }))).code).toBe("NOT_FOUND");
    expect((await rejection(mockApi.addComment(null, id, { text: "Bravo" }))).status).toBe(401);
  });

  it("accepte un commentaire sur une vidéo en cours d'analyse (le contrat ne l'interdit pas)", async () => {
    const running = (await mockApi.listVideos(PATIENT_1)).find((v) => v.status === "processing")?.id ?? "";
    await expect(mockApi.addComment(KINE, running, { text: "Je regarde dès que c'est prêt." })).resolves.toBeTruthy();
  });
});

describe("programmes", () => {
  const PATIENT_1_ID = PATIENT_1.slice(5);
  const items = [
    { exercise: "squat" as const, sets: 4, reps: 12, frequency_per_week: 5, instructions: "Genoux au-dessus des pieds." },
    { exercise: "arm_abduction" as const, sets: 2, reps: 8, frequency_per_week: 3 },
  ];

  it("le patient lit son programme de démo ; le kiné aussi (getPatientProgram)", async () => {
    const mine = await mockApi.getMyProgram(PATIENT_1);
    expect(mine).toMatchObject({ patient_id: PATIENT_1_ID, items: [{ exercise: "squat", sets: 3, reps: 10 }] });
    expect(await mockApi.getPatientProgram(KINE, PATIENT_1_ID)).toEqual({ kind: "program", program: mine });
  });

  it("le kiné remplace tout le programme ; le patient voit le nouveau, l'autre patient garde le sien", async () => {
    const saved = await mockApi.updatePatientProgram(KINE, PATIENT_1_ID, items);
    expect(saved.items).toHaveLength(2);
    expect(saved.items[1].instructions).toBe("");
    expect(saved.updated_at).toBe(new Date(clock).toISOString());
    expect(await mockApi.getMyProgram(PATIENT_1)).toEqual(saved);
    expect((await mockApi.getMyProgram(PATIENT_2)).items[0].exercise).toBe("arm_abduction");
    await mockApi.updatePatientProgram(KINE, PATIENT_1_ID, []); // liste vide autorisée par le contrat
    expect((await mockApi.getMyProgram(PATIENT_1)).items).toEqual([]);
  });

  it.each([{ sets: 0 }, { sets: 11 }, { reps: 51 }, { frequency_per_week: 15 }, { sets: 2.5 }])(
    "refuse une valeur hors des bornes du contrat (%o) avec un 422",
    async (change) => {
      const error = await rejection(mockApi.updatePatientProgram(KINE, PATIENT_1_ID, [{ ...items[0], ...change }]));
      expect(error).toMatchObject({ code: "VALIDATION_ERROR", status: 422 });
      expect((await mockApi.getMyProgram(PATIENT_1)).items[0].sets).toBe(3); // rien n'est enregistré
    },
  );

  it("refuse les autres rôles (403) et un patient qui n'est pas au kiné (404)", async () => {
    expect((await rejection(mockApi.updatePatientProgram(PATIENT_1, PATIENT_1_ID, items))).code).toBe("FORBIDDEN");
    expect((await rejection(mockApi.updatePatientProgram(ADMIN, PATIENT_1_ID, items))).code).toBe("FORBIDDEN");
    expect((await rejection(mockApi.getPatientProgram(PATIENT_2, PATIENT_1_ID))).code).toBe("FORBIDDEN");
    expect((await rejection(mockApi.updatePatientProgram(KINE, ADMIN.slice(5), items))).code).toBe("NOT_FOUND");
    expect((await rejection(mockApi.getMyProgram(KINE))).code).toBe("FORBIDDEN");
  });
});
