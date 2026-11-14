import { formatDateTime } from "@/lib/format";
import type { CommentOut } from "@/types/contracts";

/** Commentaires du kiné sur une vidéo, en lecture seule (l'ajout est réservé au kiné, Sprint 2). */
export function CommentList({ comments }: Readonly<{ comments: readonly CommentOut[] }>) {
  if (comments.length === 0) {
    return <p className="text-sm text-slate-600">Pas encore de commentaire de votre kinésithérapeute.</p>;
  }
  return (
    <ul className="space-y-3">
      {[...comments]
        .sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at))
        .map((c) => (
          <li key={c.id} className="rounded-lg bg-brand-mint p-3">
            <p className="whitespace-pre-line">{c.text}</p>
            <p className="mt-1 text-xs text-slate-700">
              Votre kinésithérapeute · <time dateTime={c.created_at}>{formatDateTime(c.created_at)}</time>
            </p>
          </li>
        ))}
    </ul>
  );
}
