import { formatDateTime } from "@/lib/format";
import type { CommentOut } from "@/types/contracts";

/** Utilisateur connecté, pour signer ses propres commentaires (côté kiné). */
export interface CommentViewer {
  id: string;
  name: string;
}

/**
 * Commentaires du kiné sur une vidéo, du plus ancien au plus récent (le formulaire d'ajout est CommentForm).
 * `audience` : textes adressés au patient (« votre kinésithérapeute ») ou au kiné. C2 ne donne que `kine_id` :
 * aucun nom n'est inventé ; seul le kiné connecté voit son propre nom sur ses commentaires.
 */
export function CommentList({
  comments,
  audience = "patient",
  viewer,
}: Readonly<{ comments: readonly CommentOut[]; audience?: "patient" | "kine"; viewer?: CommentViewer }>) {
  const author = (comment: CommentOut) => {
    if (audience === "patient") return "Votre kinésithérapeute";
    return viewer && comment.kine_id === viewer.id ? `${viewer.name} (vous)` : "Kinésithérapeute";
  };
  if (comments.length === 0) {
    return (
      <p className="text-sm text-slate-600">
        {audience === "patient"
          ? "Pas encore de commentaire de votre kinésithérapeute."
          : "Aucun commentaire sur cette vidéo pour l'instant."}
      </p>
    );
  }
  return (
    <ul className="space-y-3">
      {[...comments]
        .sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at))
        .map((c) => (
          <li key={c.id} className="rounded-lg bg-brand-mint p-3">
            <p className="whitespace-pre-line break-words">{c.text}</p>
            <p className="mt-1 text-xs text-slate-700">
              {author(c)} · <time dateTime={c.created_at}>{formatDateTime(c.created_at)}</time>
            </p>
          </li>
        ))}
    </ul>
  );
}
