import { describe, expect, it } from "vitest";
import { ApiRequestError, CLIENT_ERROR } from "./api-error";
import { MAX_VIDEO_BYTES } from "./constants";
import { checkVideoDuration, checkVideoFile, missingSteps, uploadErrorMessage } from "./video-checks";

const MB = 1024 * 1024;

describe("checkVideoFile", () => {
  it.each(["squat.mp4", "SQUAT.MP4", "bras.mov", "IMG_0042.MOV"])("accepte %s", (name) => {
    expect(checkVideoFile({ name, size: 10 * MB })).toEqual([]);
  });

  it.each(["squat.avi", "squat.webm", "squat.mp4.txt", "squat"])("refuse l'extension de %s", (name) => {
    expect(checkVideoFile({ name, size: MB }).map((p) => p.code)).toEqual(["EXTENSION"]);
  });

  it("accepte exactement 50 Mo, refuse au-delà, et refuse un fichier vide", () => {
    expect(checkVideoFile({ name: "a.mp4", size: MAX_VIDEO_BYTES })).toEqual([]);
    const tooBig = checkVideoFile({ name: "a.mp4", size: MAX_VIDEO_BYTES + 1 });
    expect(tooBig.map((p) => p.code)).toEqual(["SIZE"]);
    expect(tooBig[0].message).toContain("50 Mo");
    expect(checkVideoFile({ name: "a.mp4", size: 0 }).map((p) => p.code)).toEqual(["EMPTY"]);
  });

  it("cumule les problèmes", () => {
    expect(checkVideoFile({ name: "a.avi", size: 80 * MB }).map((p) => p.code)).toEqual(["EXTENSION", "SIZE"]);
  });
});

describe("checkVideoDuration", () => {
  it("suit la règle de l'IA : durée arrondie au dixième ≤ 60 s", () => {
    expect(checkVideoDuration(24.5)).toBeNull();
    expect(checkVideoDuration(60.04)).toBeNull();
    expect(checkVideoDuration(60.05)?.code).toBe("DURATION");
    expect(checkVideoDuration(95)?.message).toContain("1 min 35 s");
  });
});

describe("missingSteps", () => {
  const ok = { durationState: "ok" as const, problems: [] };

  it("rien ne manque quand tout est prêt (durée lue ou illisible)", () => {
    expect(missingSteps("squat", ok, true)).toEqual([]);
    expect(missingSteps("squat", { ...ok, durationState: "unknown" }, true)).toEqual([]);
  });

  it("bloque sans consentement, sans exercice, sans vidéo, pendant la lecture ou avec une vidéo refusée", () => {
    expect(missingSteps("squat", ok, false)).toEqual(["donner votre consentement"]);
    expect(missingSteps(null, null, false)).toHaveLength(3);
    expect(missingSteps("squat", { ...ok, durationState: "reading" }, true)).toHaveLength(1);
    const refused = { durationState: "ok" as const, problems: [{ code: "DURATION" as const, message: "" }] };
    expect(missingSteps("squat", refused, true)).toEqual(["choisir une vidéo valide"]);
  });
});

describe("uploadErrorMessage", () => {
  it.each([
    [new ApiRequestError(CLIENT_ERROR.ABORTED, ""), "Envoi annulé."],
    [new ApiRequestError(CLIENT_ERROR.NETWORK, ""), "Le serveur ne répond pas"],
    [new ApiRequestError("EXERCISE_NOT_IN_PROGRAM", "x", 409), "ne fait pas partie de votre programme"],
    [new ApiRequestError("PAYLOAD_TOO_LARGE", "", 413), "trop lourde"],
    [new ApiRequestError("VALIDATION_ERROR", "vidéo trop longue", 422), "vidéo trop longue"],
    [new ApiRequestError("FORBIDDEN", "", 403), "ne permet pas"],
  ])("traduit %o", (error, expected) => {
    expect(uploadErrorMessage(error)).toContain(expected);
  });
});
