// Session côté navigateur : jeton et rôle renvoyés par POST /auth/login.
import type { Role } from "@/types/contracts";

export interface Session {
  token: string;
  role: Role;
}

const KEY = "coach-kine-session";

export function saveSession(session: Session): void {
  sessionStorage.setItem(KEY, JSON.stringify(session));
}

export function readSession(): Session | null {
  const raw = typeof window === "undefined" ? null : sessionStorage.getItem(KEY);
  return raw ? (JSON.parse(raw) as Session) : null;
}

export function clearSession(): void {
  sessionStorage.removeItem(KEY);
}
