// Session côté navigateur : jeton (POST /auth/login) et utilisateur (GET /me), dans le sessionStorage de l'onglet.
// Choix et limites du stockage : docs/authentification.md. Le jeton n'est jamais écrit dans la console.
// Petit « store » externe lu par React avec useSyncExternalStore (pas de setState dans un effet).
import type { UserOut } from "@/types/contracts";

export interface Session {
  token: string;
  user: UserOut;
}

const KEY = "coach-kine-session";
const listeners = new Set<() => void>();
let memory: string | null = null; // repli si le sessionStorage est indisponible (tests, stockage bloqué)

// Dernière valeur lue : useSyncExternalStore exige le même objet tant que rien n'a changé.
let cachedRaw: string | null = null;
let cachedSession: Session | null = null;

function storage(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.sessionStorage;
  } catch {
    return null; // stockage bloqué (navigation privée stricte, iframe)
  }
}

function readRaw(): string | null {
  const store = storage();
  return store ? store.getItem(KEY) : memory;
}

function writeRaw(raw: string | null): void {
  const store = storage();
  if (!store) memory = raw;
  else if (raw === null) store.removeItem(KEY);
  else store.setItem(KEY, raw);
  for (const listener of listeners) listener();
}

function isSession(value: unknown): value is Session {
  if (typeof value !== "object" || value === null) return false;
  const { token, user } = value as Partial<Session>;
  return typeof token === "string" && typeof user === "object" && user !== null && typeof user.role === "string";
}

/** Raison de la dernière fin de session : « expired » quand l'API a refusé le jeton (401). */
export type SessionEnd = "expired" | null;
let lastEnd: SessionEnd = null;

export function saveSession(session: Session): void {
  lastEnd = null;
  writeRaw(JSON.stringify(session));
}

export function readSession(): Session | null {
  const raw = readRaw();
  if (raw === cachedRaw) return cachedSession;
  cachedRaw = raw;
  try {
    const parsed: unknown = raw ? JSON.parse(raw) : null;
    cachedSession = isSession(parsed) ? parsed : null; // valeur ancienne ou corrompue : déconnecté
  } catch {
    cachedSession = null;
  }
  return cachedSession;
}

/**
 * Efface la session. `reason` est retenue avant de prévenir les abonnés : la garde d'accès (RoleGuard), qui réagit
 * à la disparition de la session, renvoie alors vers /login?expired=1 et non /login (message « session expirée »).
 */
export function clearSession(reason: SessionEnd = null): void {
  lastEnd = reason;
  writeRaw(null);
}

export function sessionEndReason(): SessionEnd {
  return lastEnd;
}

/** Page de connexion selon la raison de la fin de session. */
export function loginPath(): string {
  return lastEnd === "expired" ? "/login?expired=1" : "/login";
}

export function subscribeSession(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
