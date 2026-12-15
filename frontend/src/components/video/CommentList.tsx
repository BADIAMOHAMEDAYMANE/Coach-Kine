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
      <p className="text-sm text-ink-soft">
        {audience === "patient"
          ? "Votre kiné n'a pas encore commenté cette séance."
          : "Aucun commentaire sur cette vidéo pour l'instant."}
      </p>
    );
  }
  const large = audience === "patient";
  return (
    <ul className="space-y-4">
      {[...comments]
        .sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at))
        .map((c) => (
          <li key={c.id} className="relative rounded-3xl rounded-tl-md bg-tape-wash px-5 pt-5 pb-4">
            <span aria-hidden="true" className="tape absolute -top-2.5 left-8 h-4 w-16 -rotate-3 bg-tape/80" />
            <p className={`whitespace-pre-line break-words text-ink ${large ? "text-lg leading-relaxed" : ""}`}>
              {c.text}
            </p>
            <p className="mt-3 text-sm text-ink-soft">
              {author(c)} · <time dateTime={c.created_at}>{formatDateTime(c.created_at)}</time>
            </p>
          </li>
        ))}
    </ul>
  );
}
