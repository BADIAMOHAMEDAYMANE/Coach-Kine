// Session côté navigateur : jeton et rôle renvoyés par POST /auth/login.
// Petit « store » externe lu par React avec useSyncExternalStore (pas de setState dans un effet).
import type { Role } from "@/types/contracts";

export interface Session {
  token: string;
  role: Role;
}

const KEY = "coach-kine-session";
const listeners = new Set<() => void>();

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

function notify(): void {
  for (const listener of listeners) listener();
}

export function saveSession(session: Session): void {
  storage()?.setItem(KEY, JSON.stringify(session));
  notify();
}

export function readSession(): Session | null {
  const raw = storage()?.getItem(KEY) ?? null;
  if (raw === cachedRaw) return cachedSession;
  cachedRaw = raw;
  try {
    cachedSession = raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    cachedSession = null; // valeur corrompue : considérée comme déconnectée
  }
  return cachedSession;
}

export function clearSession(): void {
  storage()?.removeItem(KEY);
  notify();
}

export function subscribeSession(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
