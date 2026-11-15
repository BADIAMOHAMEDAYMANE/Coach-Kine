import { describe, expect, it, vi } from "vitest";
import { ApiRequestError, handleUnauthorized, setUnauthorizedHandler, toApiRequestError } from "./api-error";

describe("toApiRequestError", () => {
  it("garde le code et le détail d'un ApiError du contrat C2", () => {
    const error = toApiRequestError(403, { code: "FORBIDDEN", detail: "Accès refusé" });
    expect(error).toBeInstanceOf(ApiRequestError);
    expect(error).toMatchObject({ code: "FORBIDDEN", detail: "Accès refusé", status: 403, message: "Accès refusé" });
  });

  it("déduit le code du statut quand la réponse suit le format par défaut de FastAPI", () => {
    const error = toApiRequestError(422, { detail: [{ loc: ["body", "email"], msg: "invalid" }] });
    expect(error.code).toBe("VALIDATION_ERROR");
    expect(error.detail).toContain("email");
  });

  it("ne perd jamais le statut sans corps lisible", () => {
    expect(toApiRequestError(502, null, "Bad Gateway")).toMatchObject({ code: "SERVER_ERROR", detail: "Bad Gateway" });
    expect(toApiRequestError(418, null)).toMatchObject({ code: "HTTP_ERROR", detail: "Erreur HTTP 418" });
  });
});

describe("handleUnauthorized", () => {
  it("appelle le gestionnaire enregistré, puis plus rien une fois retiré", () => {
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    handleUnauthorized();
    setUnauthorizedHandler(null);
    handleUnauthorized();
    expect(handler).toHaveBeenCalledTimes(1);
  });
});
