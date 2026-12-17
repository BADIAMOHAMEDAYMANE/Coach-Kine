import { flaggedParts, poseFor } from "@/lib/pose";
import type { Exercise } from "@/types/contracts";

export type FigureTone = "ok" | "fix" | "muted" | "night";

const PALETTE: Record<FigureTone, { body: string; joint: string; flag: string; ground: string }> = {
  ok: {
    body: "var(--color-tape)",
    joint: "var(--color-tape-deep)",
    flag: "var(--color-rose)",
    ground: "var(--color-line)",
  },
  fix: { body: "var(--color-ink)", joint: "var(--color-ink)", flag: "var(--color-rose)", ground: "var(--color-line)" },
  muted: {
    body: "var(--color-ink-faint)",
    joint: "var(--color-ink-faint)",
    flag: "var(--color-rose)",
    ground: "var(--color-line)",
  },
  night: { body: "#e9f0fa", joint: "#ffffff", flag: "#ff6f9c", ground: "rgb(255 255 255 / 0.25)" },
};

/**
 * Silhouette en fil de fer, schématique (lib/pose.ts) : calculée à partir de l'exercice, de `key_angle_deg` et des
 * codes d'erreur C5. Les parties du corps concernées par une erreur sont tracées en rose, plus épaisses et entourées
 * d'un halo : la couleur n'est jamais la seule information (le verdict est écrit à côté).
 */
export function PoseFigure({
  exercise,
  angle,
  errors = [],
  tone = "fix",
  className,
  label,
}: Readonly<{
  exercise: Exercise;
  angle: number | null | undefined;
  errors?: readonly string[];
  tone?: FigureTone;
  className?: string;
  /** Texte alternatif ; sans lui, la figure est décorative. */
  label?: string;
}>) {
  const pose = poseFor(exercise, angle, errors);
  const flagged = flaggedParts(errors);
  const colors = PALETTE[tone];
  // Un halo par point (deux parties peuvent partager le même point, ex. genoux et tibias)
  const halos = [
    ...new Map(
      [...flagged].flatMap((part) => {
        const p = pose.anchors[part];
        return p ? [[`${p[0]},${p[1]}`, p] as const] : [];
      }),
    ).entries(),
  ];

  return (
    <svg
      viewBox="0 0 72 100"
      className={className}
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      focusable="false"
    >
      <line
        x1={pose.ground[0]}
        x2={pose.ground[1]}
        y1={97.5}
        y2={97.5}
        stroke={colors.ground}
        strokeWidth={1.5}
        strokeLinecap="round"
      />
      {halos.map(([key, p]) => (
        <circle key={key} cx={p[0]} cy={p[1]} r={6.5} fill={colors.flag} opacity={0.18} />
      ))}
      <g strokeLinecap="round" strokeLinejoin="round" fill="none">
        {pose.segments.map((s) => {
          const hot = s.part !== undefined && flagged.has(s.part);
          return (
            <line
              key={`${s.from.join(",")}-${s.to.join(",")}`}
              x1={s.from[0]}
              y1={s.from[1]}
              x2={s.to[0]}
              y2={s.to[1]}
              stroke={hot ? colors.flag : colors.body}
              strokeWidth={hot ? 4 : 3.2}
            />
          );
        })}
      </g>
      <circle
        cx={pose.head[0]}
        cy={pose.head[1]}
        r={5.6}
        fill="none"
        stroke={flagged.has("head") ? colors.flag : colors.body}
        strokeWidth={flagged.has("head") ? 3.6 : 3}
      />
      {pose.joints.map((j) => (
        <circle key={`j${j[0]}-${j[1]}`} cx={j[0]} cy={j[1]} r={1.7} fill={colors.joint} />
      ))}
    </svg>
  );
}
