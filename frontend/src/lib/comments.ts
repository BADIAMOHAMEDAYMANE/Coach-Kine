// Règles des commentaires du kiné (C2 CommentIn / CommentOut), sans React : partagées par le formulaire et le mock.
import type { CommentOut } from "@/types/contracts";
import { ApiRequestError, CLIENT_ERROR } from "./api-error";
import { COMMENT_LIMITS } from "./contract-limits";

/**
 * Longueur comptée comme l'API (Pydantic compte les caractères Unicode) : une émoji compte pour 1, alors que
 * `string.length` de JavaScript la compterait pour 2.
 */
export function commentLength(text: string): number {
  return Array.from(text).length;
}

/** Problème d'un commentaire avant l'envoi, ou null s'il peut partir. Le texte envoyé est `text.trim()`. */
export function commentProblem(text: string): string | null {
  const length = commentLength(text.trim());
  if (length < COMMENT_LIMITS.min) return "Écrivez un commentaire avant de l'envoyer.";
  if (length > COMMENT_LIMITS.max)
    return `Le commentaire dépasse ${COMMENT_LIMITS.max} caractères : raccourcissez-le de ${length - COMMENT_LIMITS.max}.`;
  return null;
}

/**
 * Commentaires de la vidéo et ceux ajoutés depuis l'ouverture de la page, sans doublon (un rafraîchissement peut
 * déjà les contenir), du plus ancien au plus récent.
 */
export function mergeComments(current: readonly CommentOut[], added: readonly CommentOut[]): CommentOut[] {
  const byId = new Map<string, CommentOut>();
  for (const comment of [...current, ...added]) byId.set(comment.id, comment);
  return [...byId.values()].sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at));
}

/** Message français quand un commentaire n'a pas pu être envoyé (le texte saisi est conservé). */
export function commentErrorMessage(error: unknown): string {
  if (!(error instanceof ApiRequestError)) return "Le commentaire n'a pas pu être envoyé. Réessayez.";
  if (error.code === CLIENT_ERROR.NETWORK) return "Le serveur est injoignable. Vérifiez votre connexion puis réessayez.";
  if (error.code === CLIENT_ERROR.CONFIG) return "Application mal configurée : adresse de l'API manquante.";
  if (error.status === 403) return "Vous ne pouvez commenter que les vidéos de vos patients.";
  if (error.status === 404) return "Cette vidéo est introuvable : elle a peut-être été supprimée.";
  if (error.status === 422) return `Commentaire refusé par le serveur : ${error.detail}`;
  if (error.status >= 500) return "Le serveur a rencontré une erreur. Réessayez dans un instant.";
  return `Le commentaire n'a pas pu être envoyé : ${error.detail}`;
}
