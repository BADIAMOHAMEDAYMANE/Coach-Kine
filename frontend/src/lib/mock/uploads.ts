// Vidéos envoyées en mode mock : gardées dans le sessionStorage de l'onglet (survivent à un rechargement de
// page, disparaissent à la fermeture de l'onglet). Le fichier vidéo lui-même n'est jamais conservé.
import type { Exercise } from "@/types/contracts";

export interface MockUpload {
  id: string;
  patient_id: string;
  exercise: Exercise;
  uploaded_at: string;
  duration_s: number | null;
}

const KEY = "coach-kine-mock-uploads";
let memory: MockUpload[] = []; // repli si le sessionStorage est indisponible (tests, navigation privée stricte)

function storage(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.sessionStorage;
  } catch {
    return null;
  }
}

export function listUploads(): MockUpload[] {
  const store = storage();
  if (!store) return [...memory];
  try {
    const parsed: unknown = JSON.parse(store.getItem(KEY) ?? "[]");
    return Array.isArray(parsed) ? (parsed as MockUpload[]) : [];
  } catch {
    return [];
  }
}

export function addUpload(upload: MockUpload): void {
  const next = [upload, ...listUploads()];
  const store = storage();
  if (store) store.setItem(KEY, JSON.stringify(next));
  else memory = next;
}

/** Vide les envois du mock (tests, déconnexion). */
export function clearUploads(): void {
  storage()?.removeItem(KEY);
  memory = [];
}
