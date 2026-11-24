import { formatDateTime } from "@/lib/format";
import type { CommentOut } from "@/types/contracts";

/**
 * Commentaires du kiné sur une vidéo, en lecture seule. L'ajout d'un commentaire par le kiné est la tâche M5.10.
 * `audience` : textes adressés au patient (« votre kinésithérapeute ») ou au kiné.
 */
export function CommentList({
  comments,
  audience = "patient",
}: Readonly<{ comments: readonly CommentOut[]; audience?: "patient" | "kine" }>) {
  const author = audience === "patient" ? "Votre kinésithérapeute" : "Kinésithérapeute";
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
            <p className="whitespace-pre-line">{c.text}</p>
            <p className="mt-1 text-xs text-slate-700">
              {author} · <time dateTime={c.created_at}>{formatDateTime(c.created_at)}</time>
            </p>
          </li>
        ))}
    </ul>
  );
}
