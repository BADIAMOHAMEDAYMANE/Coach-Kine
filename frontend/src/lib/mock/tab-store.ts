// Données écrites par le mode mock (envois, commentaires, programmes) : gardées dans le sessionStorage de l'onglet.
// Elles survivent à un rechargement et à une déconnexion (le patient voit ce que le kiné vient d'écrire dans le
// même onglet) et disparaissent à la fermeture de l'onglet. Aucun fichier vidéo n'est conservé.

const memory = new Map<string, unknown[]>(); // repli si le sessionStorage est indisponible (tests, stockage bloqué)

function storage(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.sessionStorage;
  } catch {
    return null;
  }
}

export function readList<T>(key: string): T[] {
  const store = storage();
  if (!store) return [...((memory.get(key) as T[] | undefined) ?? [])];
  try {
    const parsed: unknown = JSON.parse(store.getItem(key) ?? "[]");
    return Array.isArray(parsed) ? (parsed as T[]) : [];
  } catch {
    return [];
  }
}

export function writeList<T>(key: string, list: readonly T[]): void {
  const store = storage();
  if (store) store.setItem(key, JSON.stringify(list));
  else memory.set(key, [...list]);
}

export function clearList(key: string): void {
  storage()?.removeItem(key);
  memory.delete(key);
}
