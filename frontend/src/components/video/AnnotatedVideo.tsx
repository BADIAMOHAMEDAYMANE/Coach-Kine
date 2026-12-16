"use client";

import { type Ref, useState } from "react";
import { MOCK } from "@/lib/config";
import { resolveMediaUrl } from "@/lib/results";

/**
 * Lecteur de la vidéo annotée (squelette et répétitions dessinés par l'IA). Message adapté si elle n'existe pas
 * encore, si l'on est en mode démo (pas de serveur vidéo), ou si elle ne se charge pas.
 * `ref` donne accès à l'élément <video> pour aller au moment d'une répétition.
 */
export function AnnotatedVideo({
  url,
  ref,
  onAvailable,
}: Readonly<{
  url: string | null | undefined;
  ref?: Ref<HTMLVideoElement>;
  onAvailable?: (available: boolean) => void;
}>) {
  const [failed, setFailed] = useState(false);
  const src = MOCK ? null : resolveMediaUrl(url);

  let message: string | null = null;
  if (!url) message = "La vidéo annotée n'est pas encore disponible pour cette analyse.";
  else if (MOCK) message = "Mode démo : la vidéo annotée n'est pas disponible (aucun serveur vidéo).";
  else if (!src || failed) message = "La vidéo annotée n'a pas pu être chargée. Réessayez plus tard.";

  if (message || !src) {
    return <p className="rounded-2xl bg-surface p-5 text-sm text-ink-soft ring-1 ring-line">{message}</p>;
  }
  return (
    // Vidéo de l'exercice du patient, sans paroles : pas de sous-titres.
    <video
      ref={ref}
      src={src}
      controls
      playsInline
      preload="metadata"
      aria-label="Vidéo annotée de l'exercice"
      onLoadedMetadata={() => onAvailable?.(true)}
      onError={() => {
        setFailed(true);
        onAvailable?.(false);
      }}
      className="aspect-video w-full rounded-[1.25rem] bg-black"
    />
  );
}
