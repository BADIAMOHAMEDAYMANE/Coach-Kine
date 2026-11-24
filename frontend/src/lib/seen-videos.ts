// « Nouvelles vidéos » de l'espace kiné. L'API (C2) ne dit pas si le kiné a déjà consulté une vidéo : le
// navigateur retient, par kiné et par patient, les vidéos déjà vues avec un résultat (done ou failed).
// Une vidéo terminée qui n'est pas dans cette liste est « nouvelle ». Limites : docs/espace-kine.md.
// Petit store externe lu par React avec useSyncExternalStore, comme la session.
import type { Status2 } from "@/types/contracts";
import { isFinal } from "./results";

/** Vidéos vues, par patient : { [patientId]: [videoId, …] }. */
export type SeenByPatient = Readonly<Record<string, readonly string[]>>;

const PREFIX = "coach-kine-seen:";
const EMPTY: SeenByPatient = Object.freeze({});
const listeners = new Set<() => void>();
const memory = new Map<string, string>(); // repli si le localStorage est indisponible (tests, stockage bloqué)
const cache = new Map<string, { raw: string | null; value: SeenByPatient }>();

function storage(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    return null;
  }
}

function readRaw(key: string): string | null {
  const store = storage();
  return store ? store.getItem(key) : (memory.get(key) ?? null);
}

function parse(raw: string | null): SeenByPatient {
  try {
    const value: unknown = raw ? JSON.parse(raw) : null;
    if (typeof value !== "object" || value === null || Array.isArray(value)) return EMPTY;
    const entries = Object.entries(value).filter(
      (entry): entry is [string, string[]] => Array.isArray(entry[1]) && entry[1].every((id) => typeof id === "string"),
    );
    return Object.freeze(Object.fromEntries(entries));
  } catch {
    return EMPTY; // valeur corrompue : tout redevient « nouveau », sans erreur
  }
}

/** Vidéos vues par ce kiné. Renvoie le même objet tant que rien n'a changé (useSyncExternalStore). */
export function readSeen(kineId: string): SeenByPatient {
  const key = PREFIX + kineId;
  const raw = readRaw(key);
  const cached = cache.get(key);
  if (cached && cached.raw === raw) return cached.value;
  const value = parse(raw);
  cache.set(key, { raw, value });
  return value;
}

/** Ajoute des vidéos à la liste des vidéos vues de ce patient (sans rien écrire si rien ne change). */
export function markSeen(kineId: string, patientId: string, videoIds: readonly string[]): void {
  const seen = readSeen(kineId);
  const current = new Set(seen[patientId] ?? []);
  if (videoIds.every((id) => current.has(id))) return;
  for (const id of videoIds) current.add(id);
  const raw = JSON.stringify({ ...seen, [patientId]: [...current] });
  const key = PREFIX + kineId;
  const store = storage();
  try {
    if (store) store.setItem(key, raw);
    else memory.set(key, raw);
  } catch {
    memory.set(key, raw); // quota dépassé : garder au moins le temps de la page
  }
  for (const listener of listeners) listener();
}

export function subscribeSeen(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export const NO_SEEN = EMPTY;

/** Vidéos « nouvelles » : résultat disponible (done ou failed) et jamais vues par le kiné. */
export function newVideoIds(
  videos: readonly { id: string; status: Status2 }[],
  seenIds: readonly string[] | undefined,
): Set<string> {
  const seen = new Set(seenIds ?? []);
  return new Set(videos.filter((v) => isFinal(v.status) && !seen.has(v.id)).map((v) => v.id));
}
