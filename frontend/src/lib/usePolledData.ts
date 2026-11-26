"use client";

import { useCallback, useEffect, useState } from "react";
import { loadErrorMessage, POLL_INTERVAL_MS } from "./results";

interface PolledState<T> {
  data: T | null;
  error: string | null;
  /** Nombre de chargements terminés : relance le minuteur après chaque réponse. */
  loads: number;
}

/**
 * Charge une donnée puis la recharge toutes les `intervalMs` tant que `shouldPoll(data)` est vrai (ex. une vidéo
 * en attente). S'arrête dès que tout est terminé ; une erreur passagère garde les dernières données affichées.
 * `load`, `shouldPoll` et `errorMessage` doivent être stables (useCallback ou fonctions de module).
 */
export function usePolledData<T>(
  load: () => Promise<T>,
  shouldPoll: (data: T) => boolean,
  intervalMs: number = POLL_INTERVAL_MS,
  errorMessage: (error: unknown) => string = loadErrorMessage,
) {
  const [state, setState] = useState<PolledState<T>>({ data: null, error: null, loads: 0 });

  const run = useCallback(() => {
    load().then(
      (data) => setState((s) => ({ data, error: null, loads: s.loads + 1 })),
      (e: unknown) => setState((s) => ({ ...s, error: errorMessage(e), loads: s.loads + 1 })),
    );
  }, [load, errorMessage]);

  useEffect(run, [run]);

  const { data, loads } = state;
  const polling = data !== null && shouldPoll(data);
  useEffect(() => {
    if (!polling) return;
    const timer = setTimeout(run, intervalMs);
    return () => clearTimeout(timer);
  }, [polling, loads, run, intervalMs]);

  return { data, error: state.error, polling, reload: run };
}
