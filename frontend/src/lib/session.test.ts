// Environnement Node : pas de sessionStorage, la session utilise le repli en mémoire (même comportement).
import { afterEach, describe, expect, it, vi } from "vitest";
import { clearSession, loginPath, readSession, saveSession, sessionEndReason, subscribeSession } from "./session";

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

  it("retient une session expirée (401) jusqu'à la connexion suivante : /login?expired=1, sans boucle", () => {
    const seen: string[] = [];
    const unsubscribe = subscribeSession(() => seen.push(loginPath())); // comme RoleGuard à la disparition
    saveSession(session);
    clearSession("expired");
    expect(sessionEndReason()).toBe("expired");
    expect(seen.at(-1)).toBe("/login?expired=1");
    saveSession(session);
    clearSession(); // déconnexion volontaire
    expect(loginPath()).toBe("/login");
    unsubscribe();
  });
});
