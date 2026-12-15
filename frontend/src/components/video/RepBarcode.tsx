import { amplitude } from "@/lib/sessions";
import type { Exercise, Repetition } from "@/types/contracts";

/**
 * Mini-histogramme d'une séance : une barre par répétition. Hauteur = amplitude du geste (`key_angle_deg` sur une
 * échelle neutre, sans objectif) ; couleur = verdict (bleu correcte, rose à corriger). Le texte alternatif donne le
 * compte, la couleur n'est donc pas la seule information.
 */
export function RepBarcode({
  exercise,
  reps,
  size = "md",
}: Readonly<{ exercise: Exercise; reps: readonly Repetition[]; size?: "sm" | "md" }>) {
  const h = size === "sm" ? 26 : 34;
  const bw = size === "sm" ? 5 : 7;
  const gap = size === "sm" ? 3 : 4;
  const w = Math.max(bw, reps.length * (bw + gap) - gap);
  const ok = reps.filter((r) => r.label === "correct").length;

  return (
    <svg
      width={w}
      height={h}
      viewBox={`0 0 ${w} ${h}`}
      role="img"
      aria-label={`${ok} répétition${ok > 1 ? "s" : ""} correcte${ok > 1 ? "s" : ""} sur ${reps.length}`}
      className="shrink-0"
    >
      {reps.map((r, i) => {
        const bh = Math.max(4, (amplitude(exercise, r.key_angle_deg) ?? 0.5) * h);
        return (
          <rect
            key={r.index}
            x={i * (bw + gap)}
            y={h - bh}
            width={bw}
            height={bh}
            rx={bw / 2}
            fill={r.label === "correct" ? "var(--color-tape)" : "var(--color-rose)"}
          />
        );
      })}
    </svg>
  );
}
