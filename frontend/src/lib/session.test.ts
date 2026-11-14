// Environnement Node : pas de sessionStorage, la session utilise le repli en mémoire (même comportement).
import { afterEach, describe, expect, it, vi } from "vitest";
import { clearSession, readSession, saveSession, subscribeSession } from "./session";

const session = {
  token: "mock-3b2e7c10-5f4a-4c1d-8e9b-a1b2c3d4e5f6",
  user: {
    id: "3b2e7c10-5f4a-4c1d-8e9b-a1b2c3d4e5f6",
    email: "patient1@demo.local",
    full_name: "Patient Un",
    role: "patient" as const,
    active: true,
  },
};

afterEach(() => clearSession());

describe("session", () => {
  it("enregistre, relit puis efface la session", () => {
    expect(readSession()).toBeNull();
    saveSession(session);
    expect(readSession()).toEqual(session);
    clearSession();
    expect(readSession()).toBeNull();
  });

  it("renvoie le même objet tant que rien ne change (exigence de useSyncExternalStore)", () => {
    saveSession(session);
    expect(readSession()).toBe(readSession());
  });

  it("prévient les abonnés à chaque changement, jusqu'au désabonnement", () => {
    const listener = vi.fn();
    const unsubscribe = subscribeSession(listener);
    saveSession(session);
    clearSession();
    unsubscribe();
    saveSession(session);
    expect(listener).toHaveBeenCalledTimes(2);
  });
});
