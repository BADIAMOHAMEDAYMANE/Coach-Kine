"use client";

// Résumés des résultats pour les tableaux du kiné. VideoOut (GET /videos) ne contient ni le nombre de répétitions
// ni les erreurs : il faut GET /videos/{id} pour chaque vidéo terminée. Pour ne pas surcharger l'API :
// - seulement les vidéos terminées (done, failed) affichées ;
// - au plus MAX_CONCURRENT requêtes à la fois (file d'attente) ;
// - cache par session : un résultat terminé ne change plus, il n'est jamais rechargé.
import { useEffect, useState } from "react";
import type { VideoDetail, VideoOut } from "@/types/contracts";
import { api } from "./api";
import { isFinal } from "./results";
import { readSession } from "./session";

export const MAX_CONCURRENT = 3;

type Task = () => void;

/** File d'attente qui exécute au plus `limit` tâches en même temps. */
export function createLimiter(limit: number) {
  let active = 0;
  const waiting: Task[] = [];
  const next = () => {
    if (active >= limit) return;
    const task = waiting.shift();
    if (!task) return;
    active++;
    task();
  };
  return function run<T>(job: () => Promise<T>): Promise<T> {
    return new Promise<T>((resolve, reject) => {
      waiting.push(() => {
        job()
          .then(resolve, reject)
          .finally(() => {
            active--;
            next();
          });
      });
      next();
    });
  };
}

/** Cache de promesses par clé ; une promesse en échec est retirée pour pouvoir réessayer. */
export function createCache<T>(load: (id: string) => Promise<T>) {
  const entries = new Map<string, Promise<T>>();
  return {
    get(key: string, id: string): Promise<T> {
      const existing = entries.get(key);
      if (existing) return existing;
      const promise = load(id);
      entries.set(key, promise);
      promise.catch(() => entries.delete(key));
      return promise;
    },
    size: () => entries.size,
  };
}

const limit = createLimiter(MAX_CONCURRENT);
const details = createCache((id) => limit(() => api.getVideo(id)));

/** Clé de cache : session + vidéo + statut (un autre utilisateur du même onglet ne réutilise pas le cache). */
function cacheKey(id: string, status: string): string {
  return `${readSession()?.token ?? ""}|${id}|${status}`;
}

export type DetailState = VideoDetail | "loading" | "error";

/** Détails des vidéos terminées de la liste, chargés progressivement ; les autres vidéos sont ignorées. */
export function useVideoDetails(videos: readonly VideoOut[]): Readonly<Record<string, DetailState>> {
  const [loaded, setLoaded] = useState<Record<string, VideoDetail | "error">>({});
  const finals = videos.filter((v) => isFinal(v.status));
  const wanted = finals.map((v) => `${v.id}:${v.status}`).join(",");

  useEffect(() => {
    let cancelled = false;
    for (const item of wanted ? wanted.split(",") : []) {
      const [id, status] = item.split(":");
      details
        .get(cacheKey(id, status), id)
        .then(
          (detail) => {
            if (!cancelled) setLoaded((s) => ({ ...s, [id]: detail }));
          },
          () => {
            if (!cancelled) setLoaded((s) => ({ ...s, [id]: "error" }));
          },
        );
    }
    return () => {
      cancelled = true;
    };
  }, [wanted]);

  const result: Record<string, DetailState> = {};
  for (const v of finals) {
    const detail = loaded[v.id];
    result[v.id] = detail === undefined || (detail !== "error" && detail.status !== v.status) ? "loading" : detail;
  }
  return result;
}
