"use client";

import type { ChangeEvent } from "react";
import { MAX_VIDEO_MB, MAX_VIDEO_SECONDS, VIDEO_ACCEPT } from "@/lib/constants";
import { formatDuration, formatMegabytes } from "@/lib/format";
import type { SelectedVideo } from "@/lib/video-checks";

const buttonClass =
  "flex min-h-12 cursor-pointer items-center justify-center rounded-lg border-2 border-brand px-4 font-semibold " +
  "text-brand-dark hover:bg-brand-mint has-focus-visible:outline-2 has-focus-visible:outline-offset-2 " +
  "has-focus-visible:outline-brand has-disabled:cursor-not-allowed has-disabled:opacity-60";

/** Choix ou prise de la vidéo, résultat des contrôles et aperçu. */
export function VideoPicker({
  selected,
  onSelect,
  disabled,
}: Readonly<{ selected: SelectedVideo | null; onSelect: (file: File) => void; disabled?: boolean }>) {
  function onChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.currentTarget.files?.[0];
    event.currentTarget.value = ""; // permet de reprendre le même fichier après une erreur
    if (file) onSelect(file);
  }

  return (
    <section aria-labelledby="video-title" className="space-y-3">
      <h2 id="video-title" className="font-semibold">
        3. Votre vidéo
      </h2>
      <p id="video-rules" className="text-sm text-slate-600">
        MP4 ou MOV, {MAX_VIDEO_SECONDS} secondes et {MAX_VIDEO_MB} Mo au maximum.
      </p>
      <div className="grid gap-2 sm:grid-cols-2">
        {/* Sur téléphone, « capture » ouvre directement la caméra ; ce bouton n'apparaît que sur écran tactile. */}
        <label className={`${buttonClass} hidden pointer-coarse:flex`}>
          Filmer maintenant
          <input
            type="file"
            accept={VIDEO_ACCEPT}
            capture="environment"
            onChange={onChange}
            disabled={disabled}
            aria-describedby="video-rules"
            className="sr-only"
          />
        </label>
        <label className={buttonClass}>
          Choisir une vidéo
          <input
            type="file"
            accept={VIDEO_ACCEPT}
            onChange={onChange}
            disabled={disabled}
            aria-describedby="video-rules"
            className="sr-only"
          />
        </label>
      </div>

      {selected && (
        <div className="space-y-2 rounded-lg border border-slate-200 p-3">
          <p className="break-all text-sm">
            <span className="font-medium">{selected.file.name}</span> · {formatMegabytes(selected.file.size)}
            {selected.durationS !== null && <> · {formatDuration(selected.durationS)}</>}
          </p>
          {selected.durationState === "reading" && (
            <output className="block text-sm text-slate-600">
              Vérification de la durée…
            </output>
          )}
          {selected.problems.length > 0 && (
            <div role="alert">
              <ul className="space-y-1 text-sm font-medium text-warn-dark">
                {selected.problems.map((p) => (
                  <li key={p.code}>✗ {p.message}</li>
                ))}
              </ul>
            </div>
          )}
          {selected.durationState === "unknown" && selected.problems.length === 0 && (
            <output className="block text-sm text-amber-900">
              Cet appareil ne sait pas lire la durée de cette vidéo. Vérifiez qu&apos;elle dure moins de {MAX_VIDEO_SECONDS}{" "}
              secondes : le serveur la contrôlera.
            </output>
          )}
          {selected.durationState === "ok" && selected.problems.length === 0 && (
            <output className="block text-sm font-medium text-green-800">
              ✓ Vidéo prête à être envoyée.
            </output>
          )}
          {selected.previewUrl && (
            // Aperçu local : la vidéo n'est envoyée qu'au clic sur « Envoyer ». Pas de sous-titres pour une vidéo du patient.
            <video
              src={selected.previewUrl}
              controls
              playsInline
              muted
              preload="metadata"
              aria-label="Aperçu de la vidéo choisie"
              className="max-h-80 w-full rounded-md bg-black"
            />
          )}
        </div>
      )}
    </section>
  );
}
