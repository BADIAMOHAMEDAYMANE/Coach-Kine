"use client";

import { type ChangeEvent, type DragEvent, useState } from "react";
import { MAX_VIDEO_MB, MAX_VIDEO_SECONDS, VIDEO_ACCEPT } from "@/lib/constants";
import { formatDuration, formatMegabytes } from "@/lib/format";
import type { SelectedVideo } from "@/lib/video-checks";
import { Icon } from "../ui/Icon";

const buttonClass =
  "flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-xl px-4 text-sm font-[600] " +
  "has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-tape " +
  "has-disabled:cursor-not-allowed has-disabled:opacity-60";

/** Choix, prise ou dépôt (glisser-déposer) de la vidéo, résultat des contrôles et aperçu. */
export function VideoPicker({
  selected,
  onSelect,
  disabled,
}: Readonly<{ selected: SelectedVideo | null; onSelect: (file: File) => void; disabled?: boolean }>) {
  const [over, setOver] = useState(false);

  function onDrop(event: DragEvent) {
    event.preventDefault();
    setOver(false);
    const file = event.dataTransfer.files[0];
    if (file && !disabled) onSelect(file);
  }

  function onChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.currentTarget.files?.[0];
    event.currentTarget.value = ""; // permet de reprendre le même fichier après une erreur
    if (file) onSelect(file);
  }

  return (
    <section aria-labelledby="video-title" className="space-y-3">
      <h2 id="video-title" className="stretch-mid text-lg font-[680]">
        3. Votre vidéo
      </h2>
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={onDrop}
        className={`flex flex-col items-center rounded-[1.75rem] border-2 border-dashed p-6 text-center transition-colors sm:p-8 ${
          over ? "border-tape bg-tape-wash" : "border-line bg-surface"
        }`}
      >
        <span aria-hidden="true" className="grid size-14 place-items-center rounded-full bg-tape-wash text-tape-deep">
          <Icon name="camera" width={26} height={26} />
        </span>
        <p className="stretch-mid mt-4 text-lg font-[680]">
          <span className="pointer-coarse:hidden">Déposez votre vidéo ici</span>
          <span className="hidden pointer-coarse:inline">Filmez ou choisissez votre vidéo</span>
        </p>
        <p id="video-rules" className="mt-1 text-sm text-ink-soft">
          MP4 ou MOV, {MAX_VIDEO_SECONDS} secondes et {MAX_VIDEO_MB} Mo au maximum.
        </p>
        <div className="mt-5 grid w-full max-w-md gap-2 sm:grid-cols-2">
          {/* Sur téléphone, « capture » ouvre directement la caméra ; ce bouton n'apparaît que sur écran tactile. */}
          <label className={`${buttonClass} hidden bg-ink text-white hover:bg-tape-deep pointer-coarse:flex`}>
            <Icon name="camera" />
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
          <label className={`${buttonClass} bg-surface text-ink ring-1 ring-line hover:ring-ink-faint`}>
            <Icon name="upload" />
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
      </div>

      {selected && (
        <div className="space-y-2 rounded-2xl bg-surface p-4 ring-1 ring-line">
          <p className="break-all text-sm">
            <span className="font-medium">{selected.file.name}</span> · {formatMegabytes(selected.file.size)}
            {selected.durationS !== null && <> · {formatDuration(selected.durationS)}</>}
          </p>
          {selected.durationState === "reading" && (
            <output className="block text-sm text-ink-soft">Vérification de la durée…</output>
          )}
          {selected.problems.length > 0 && (
            <div role="alert">
              <ul className="space-y-1 text-sm font-[600] text-rose-deep">
                {selected.problems.map((p) => (
                  <li key={p.code} className="flex items-start gap-2">
                    <Icon name="alert" width={16} height={16} className="mt-0.5 shrink-0" />
                    {p.message}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {selected.durationState === "unknown" && selected.problems.length === 0 && (
            <output className="block text-sm text-ink">
              Cet appareil ne sait pas lire la durée de cette vidéo. Vérifiez qu&apos;elle dure moins de{" "}
              {MAX_VIDEO_SECONDS} secondes : le serveur la contrôlera.
            </output>
          )}
          {selected.durationState === "ok" && selected.problems.length === 0 && (
            <output className="flex items-center gap-2 text-sm font-[600] text-tape-deep">
              <Icon name="check" width={16} height={16} />
              Vidéo prête à être envoyée.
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
              className="max-h-80 w-full rounded-xl bg-black"
            />
          )}
        </div>
      )}
    </section>
  );
}
