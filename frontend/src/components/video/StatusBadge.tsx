import { STATUS_LABEL } from "@/lib/labels";
import type { Status2 } from "@/types/contracts";
import { Icon, type IconName } from "../ui/Icon";

// Le statut est toujours écrit en toutes lettres, avec une icône : la couleur n'est jamais la seule information.
const STYLE: Record<Status2, { icon: IconName; className: string }> = {
  pending: { icon: "clock", className: "bg-line-soft text-ink" },
  processing: { icon: "clock", className: "bg-tape-wash text-tape-deep" },
  done: { icon: "check", className: "bg-tape-wash text-tape-deep" },
  failed: { icon: "alert", className: "bg-rose-wash text-rose-deep" },
};

/** Badge du statut d'une vidéo (pending, processing, done, failed). Réutilisé par l'espace kiné. */
export function StatusBadge({ status }: Readonly<{ status: Status2 }>) {
  const { icon, className } = STYLE[status];
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-[600] ${className}`}
    >
      <Icon name={icon} width={14} height={14} strokeWidth={2.2} />
      {STATUS_LABEL[status]}
    </span>
  );
}
