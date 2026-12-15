"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";

const REPLAY_MS = 3200;
const QUERY = "(prefers-reduced-motion: reduce)";

function subscribe(onChange: () => void): () => void {
  const media = globalThis.matchMedia?.(QUERY);
  media?.addEventListener("change", onChange);
  return () => media?.removeEventListener("change", onChange);
}

/** Préférence « mouvement réduit » du système (fausse côté serveur). */
export function useReducedMotion(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => globalThis.matchMedia?.(QUERY).matches ?? false,
    () => false,
  );
}

/**
 * Rejoue un geste schématique : repos → position de la répétition → repos (silhouette, pas la vidéo).
 * Avec « mouvement réduit », la silhouette reste sur la position de la répétition. Pour un autre geste, remonter le
 * composant avec une `key`.
 */
export function useReplay(peak: number, rest: number) {
  const [angle, setAngle] = useState(peak);
  const [playing, setPlaying] = useState(false);
  const frame = useRef(0);
  const reduced = useReducedMotion();

  useEffect(() => () => cancelAnimationFrame(frame.current), []);

  const stop = () => {
    cancelAnimationFrame(frame.current);
    setPlaying(false);
    setAngle(peak);
  };

  const play = () => {
    if (reduced) {
      setAngle(peak);
      return;
    }
    cancelAnimationFrame(frame.current);
    setPlaying(true);
    const t0 = performance.now();
    const tick = (now: number) => {
      const u = Math.min(1, (now - t0) / REPLAY_MS);
      const shape = 0.5 - 0.5 * Math.cos(2 * Math.PI * u);
      setAngle(rest + (peak - rest) * shape);
      if (u < 1) frame.current = requestAnimationFrame(tick);
      else {
        setPlaying(false);
        setAngle(peak);
      }
    };
    frame.current = requestAnimationFrame(tick);
  };

  return { angle, playing, play, stop, reduced };
}
