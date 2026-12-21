import { describe, expect, it } from "vitest";
import { ApiRequestError, CLIENT_ERROR } from "./api-error";
import { isEmail, loginErrorMessage, ROLE_HOME, validateCredentials } from "./auth";

describe("validateCredentials", () => {
  it("accepte un e-mail valide et un mot de passe de 8 caractères", () => {
    expect(validateCredentials("patient1@demo.local", "12345678")).toEqual({});
  });

  it.each([
    ["", "12345678", "email"],
    ["patient1", "12345678", "email"],
    ["a b@demo.local", "12345678", "email"],
    ["patient1@demo.local", "", "password"],
    ["patient1@demo.local", "1234567", "password"],
  ])("refuse %j / %j (champ %s)", (email, password, field) => {
    expect(Object.keys(validateCredentials(email, password))).toEqual([field]);
  });
});

describe("isEmail", () => {
  // Mêmes réponses que EMAIL_PATTERN de contracts/coach_contracts/api.py
  it.each([
    ["patient1@demo.local", true],
    ["a@b.c", true],
    ["a@.b.c", true],
    ["a@...", true],
    ["prenom.nom@sous.domaine.fr", true],
    ["", false],
    ["patient1", false],
    ["@demo.local", false],
    ["a@", false],
    ["a@b", false],
    ["a@b.", false],
    ["a@.b", false],
    ["a@..", false],
    ["a@b@c.d", false],
    ["a b@demo.local", false],
    ["a@demo.lo cal", false],
    ["a@demo.local\n", false],
  ])("%j → %s", (email, expected) => {
    expect(isEmail(email)).toBe(expected);
  });

  it("reste rapide sur une longue saisie invalide pleine de points", () => {
    const started = performance.now();
    expect(isEmail(`a@${".a".repeat(100_000)}!@`)).toBe(false);
    expect(isEmail(`a@${".a".repeat(100_000)} `)).toBe(false);
    expect(performance.now() - started).toBeLessThan(500);
  });
});

describe("loginErrorMessage", () => {
  it.each([
    [new ApiRequestError("INVALID_CREDENTIALS", "x", 401), "E-mail ou mot de passe incorrect."],
    [new ApiRequestError("ACCOUNT_DISABLED", "x", 403), "Ce compte est désactivé"],
    [new ApiRequestError("FORBIDDEN", "x", 403), "Ce compte est désactivé"],
    [new ApiRequestError("VALIDATION_ERROR", "password : 8 caractères", 422), "E-mail ou mot de passe incorrect."],
    [new ApiRequestError(CLIENT_ERROR.NETWORK, "x"), "Le serveur ne répond pas"],
    [new ApiRequestError(CLIENT_ERROR.TIMEOUT, "x"), "en train de démarrer"],
    [new ApiRequestError("HTTP_502", "x", 502), "en train de démarrer"],
    [new ApiRequestError(CLIENT_ERROR.CONFIG, "x"), "adresse de l'API manquante"],
    [new ApiRequestError("SERVER_ERROR", "x", 500), "Le serveur a rencontré une erreur"],
    [new Error("inattendu"), "Connexion impossible"],
  ])("traduit %o en français", (error, expected) => {
    expect(loginErrorMessage(error)).toContain(expected);
  });
});

describe("ROLE_HOME", () => {
  it("donne un espace séparé à chaque rôle", () => {
    expect(ROLE_HOME).toEqual({ patient: "/patient", kine: "/kine", admin: "/admin" });
  });
});
