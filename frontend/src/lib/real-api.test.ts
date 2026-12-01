// Règles ajoutées pour le passage sur l'API réelle (M5.11) : configuration, messages d'erreur, exercices autorisés.
import { describe, expect, it } from "vitest";
import { ApiRequestError, CLIENT_ERROR, commonErrorMessage, isServerUnavailable } from "./api-error";
import { configProblem, isValidApiUrl, withoutTrailingSlashes } from "./config";
import { chosenExercise } from "./my-program";
import { loadErrorMessage, videoLoadErrorMessage } from "./results";

describe("configuration", () => {
  it("retire les « / » finaux de l'adresse, comme l'ancienne expression /\\/+$/", () => {
    expect(withoutTrailingSlashes("https://api.exemple.fr/")).toBe("https://api.exemple.fr");
    expect(withoutTrailingSlashes("https://api.exemple.fr///")).toBe("https://api.exemple.fr");
    expect(withoutTrailingSlashes("https://api.exemple.fr/v1")).toBe("https://api.exemple.fr/v1");
    expect(withoutTrailingSlashes("")).toBe("");
    expect(withoutTrailingSlashes("///")).toBe("");
    const long = `x${"/".repeat(100_000)}y`; // aucun retour arrière, même avec beaucoup de « / »
    expect(withoutTrailingSlashes(long)).toBe(long);
  });

  it("le mode démo n'a besoin d'aucune adresse", () => {
    expect(configProblem(true, "")).toBeNull();
  });

  it("le mode réel exige une adresse http(s) complète", () => {
    expect(configProblem(false, "")).toMatch(/NEXT_PUBLIC_API_URL est vide/);
    expect(configProblem(false, "localhost:8000")).toMatch(/http:\/\/ ou https:\/\//);
    expect(configProblem(false, "ftp://api.exemple.fr")).toMatch(/invalide/);
    expect(configProblem(false, "http://localhost:8000")).toBeNull();
    expect(configProblem(false, "https://api.exemple.fr")).toBeNull();
    expect(isValidApiUrl("https://user:secret@api.exemple.fr")).toBe(false);
  });

  it("hors machine locale, l'API doit être en HTTPS (contenu mixte bloqué depuis Vercel) (M5.12)", () => {
    expect(configProblem(false, "http://api.exemple.fr")).toMatch(/doit commencer par https:\/\//);
    expect(configProblem(false, "http://20.111.27.123:8000")).toMatch(/https:\/\//);
    expect(configProblem(false, "http://127.0.0.1:8000")).toBeNull();
    expect(configProblem(false, "http://[::1]:8000")).toBeNull();
    expect(configProblem(false, "https://coach-kine.example.cloudapp.azure.com")).toBeNull();
  });
});

describe("serveur injoignable ou endormi", () => {
  it.each([
    new ApiRequestError(CLIENT_ERROR.NETWORK, "x"),
    new ApiRequestError(CLIENT_ERROR.TIMEOUT, "x"),
    new ApiRequestError("HTTP_502", "x", 502),
    new ApiRequestError("HTTP_503", "x", 503),
    new ApiRequestError("HTTP_504", "x", 504),
  ])("%o : message « en train de démarrer »", (error) => {
    expect(isServerUnavailable(error)).toBe(true);
    expect(commonErrorMessage(error)).toMatch(/en train de démarrer/);
    expect(loadErrorMessage(error)).toMatch(/Réessayez dans une minute/);
  });

  it("une erreur de l'API n'est pas une panne du serveur", () => {
    expect(isServerUnavailable(new ApiRequestError("NOT_FOUND", "x", 404))).toBe(false);
    expect(commonErrorMessage(new ApiRequestError("NOT_FOUND", "x", 404))).toBeNull();
  });
});

describe("messages de chargement", () => {
  it("vidéo : 404 (autre patient) et 422 (identifiant mal formé) donnent « introuvable »", () => {
    expect(videoLoadErrorMessage(new ApiRequestError("NOT_FOUND", "Vidéo introuvable", 404))).toMatch(/introuvable/);
    expect(videoLoadErrorMessage(new ApiRequestError("VALIDATION_ERROR", "video_id : UUID", 422))).toMatch(/introuvable/);
    expect(videoLoadErrorMessage(new ApiRequestError("VALIDATION_ERROR", "video_id : UUID", 422))).not.toMatch(/UUID/);
  });

  it("autres données : 404 neutre, sans parler de vidéo", () => {
    expect(loadErrorMessage(new ApiRequestError("NOT_FOUND", "x", 404))).not.toMatch(/vidéo/);
  });
});

describe("exercice choisi à l'envoi", () => {
  it("programme inconnu : aucune restriction", () => {
    expect(chosenExercise("arm_abduction", null)).toBe("arm_abduction");
    expect(chosenExercise(null, null)).toBeNull();
  });

  it("seuls les exercices du programme ; un seul prescrit : choisi d'office", () => {
    expect(chosenExercise("arm_abduction", ["squat"])).toBe("squat");
    expect(chosenExercise(null, ["squat"])).toBe("squat");
    expect(chosenExercise("arm_abduction", ["squat", "arm_abduction"])).toBe("arm_abduction");
    expect(chosenExercise(null, ["squat", "arm_abduction"])).toBeNull();
    expect(chosenExercise("squat", [])).toBeNull();
  });
});
