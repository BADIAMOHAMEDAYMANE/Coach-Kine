"use client";

import { createContext, type ReactNode, use, useCallback, useMemo, useSyncExternalStore } from "react";
import { api } from "@/lib/api";
import { needsPolling, sortByMostRecent } from "@/lib/results";
import { markSeen, NO_SEEN, readSeen, type SeenByPatient, subscribeSeen } from "@/lib/seen-videos";
import { usePolledData } from "@/lib/usePolledData";
import type { UserOut, VideoOut } from "@/types/contracts";
import { useAuth } from "../auth/AuthProvider";

interface Resource<T> {
  data: T | null;
  error: string | null;
  reload: () => void;
}

interface KineData {
  kineId: string;
  /** GET /kine/patients : les patients du kiné connecté (filtrés par l'API). */
  patients: Resource<UserOut[]>;
  /** GET /videos : les vidéos de tous ses patients, plus récentes d'abord, rafraîchies tant qu'une analyse tourne. */
  videos: Resource<VideoOut[]> & { polling: boolean };
  /** Vidéos déjà consultées, par patient (navigateur seulement, voir lib/seen-videos.ts). */
  seen: SeenByPatient;
  markSeen: (patientId: string, videoIds: readonly string[]) => void;
}

const KineDataContext = createContext<KineData | null>(null);

const loadPatients = () => api.listPatients();
const loadVideos = () => api.listVideos().then(sortByMostRecent);
const never = () => false;

/**
 * Données partagées par toutes les pages de l'espace kiné : chargées une seule fois pour la colonne des patients
 * et la page affichée, au lieu d'un chargement par composant.
 */
export function KineDataProvider({ children }: Readonly<{ children: ReactNode }>) {
  const { session } = useAuth();
  const kineId = session?.user.id ?? "";
  const patients = usePolledData(loadPatients, never);
  const videos = usePolledData(loadVideos, needsPolling);

  const subscribe = useCallback((listener: () => void) => subscribeSeen(listener), []);
  const getSeen = useCallback(() => (kineId ? readSeen(kineId) : NO_SEEN), [kineId]);
  const seen = useSyncExternalStore(subscribe, getSeen, () => NO_SEEN);
  const mark = useCallback(
    (patientId: string, videoIds: readonly string[]) => {
      if (kineId && videoIds.length > 0) markSeen(kineId, patientId, videoIds);
    },
    [kineId],
  );

  const value = useMemo<KineData>(
    () => ({
      kineId,
      patients: { data: patients.data, error: patients.error, reload: patients.reload },
      videos: { data: videos.data, error: videos.error, reload: videos.reload, polling: videos.polling },
      seen,
      markSeen: mark,
    }),
    [kineId, patients.data, patients.error, patients.reload, videos.data, videos.error, videos.reload, videos.polling, seen, mark],
  );
  return <KineDataContext value={value}>{children}</KineDataContext>;
}

export function useKineData(): KineData {
  const value = use(KineDataContext);
  if (!value) throw new Error("useKineData doit être utilisé sous <KineDataProvider>");
  return value;
}
