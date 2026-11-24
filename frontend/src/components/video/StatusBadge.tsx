import { STATUS_LABEL } from "@/lib/labels";
import type { Status2 } from "@/types/contracts";

// Le statut est toujours écrit en toutes lettres, avec un symbole : la couleur n'est jamais la seule information.
const STYLE: Record<Status2, { icon: string; className: string }> = {
  pending: { icon: "◷", className: "bg-slate-100 text-slate-800 ring-slate-300" },
  processing: { icon: "↻", className: "bg-sky-50 text-sky-900 ring-sky-300" },
  done: { icon: "✓", className: "bg-green-50 text-green-900 ring-green-300" },
  failed: { icon: "!", className: "bg-orange-50 text-warn-dark ring-orange-300" },
};

/** Badge du statut d'une vidéo (pending, processing, done, failed). Réutilisé par l'espace kiné. */
export function StatusBadge({ status }: Readonly<{ status: Status2 }>) {
  const { icon, className } = STYLE[status];
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-sm font-medium ring-1 ring-inset ${className}`}
    >
      <span aria-hidden="true">{icon}</span>
      {STATUS_LABEL[status]}
    </span>
  );
}
