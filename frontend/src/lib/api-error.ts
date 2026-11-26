// Erreurs de l'API (contrat C2) : toutes les réponses d'erreur ont le format ApiError { code, detail }.
import type { ApiError } from "@/types/contracts";

/** Codes produits par le client lui-même, quand l'API ne répond pas avec un ApiError. */
export const CLIENT_ERROR = {
  /** Réseau coupé, API éteinte ou CORS refusé : aucune réponse lisible. */
  NETWORK: "NETWORK_ERROR",
  /** NEXT_PUBLIC_API_URL absente en mode réel. */
  CONFIG: "CONFIG_ERROR",
  /** Envoi annulé par l'utilisateur. */
  ABORTED: "ABORTED",
  /** Pas de réponse dans le délai (API en train de démarrer ou surchargée). */
  TIMEOUT: "TIMEOUT",
} as const;

/** Code utilisé quand une réponse d'erreur ne suit pas le format ApiError (à signaler à M4). */
const CODE_BY_STATUS: Record<number, string> = {
  400: "BAD_REQUEST",
  401: "UNAUTHORIZED",
  403: "FORBIDDEN",
  404: "NOT_FOUND",
  413: "PAYLOAD_TOO_LARGE",
  415: "UNSUPPORTED_MEDIA_TYPE",
  422: "VALIDATION_ERROR",
};

/** Erreur typée levée par le client de l'API : `code` et `detail` du contrat, plus le statut HTTP (0 sans réponse). */
export class ApiRequestError extends Error implements ApiError {
  readonly code: string;
  readonly detail: string;
  readonly status: number;

  constructor(code: string, detail: string, status = 0) {
    super(detail);
    this.name = "ApiRequestError";
    this.code = code;
    this.detail = detail;
    this.status = status;
  }
}

function isApiError(value: unknown): value is ApiError {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  return typeof record.code === "string" && typeof record.detail === "string";
}

/**
 * Transforme le corps d'une réponse d'erreur en ApiRequestError.
 * Accepte aussi le format par défaut de FastAPI ({ detail }) pour ne jamais perdre le message.
 */
export function toApiRequestError(status: number, body: unknown, statusText = ""): ApiRequestError {
  if (isApiError(body)) return new ApiRequestError(body.code, body.detail, status);
  const code = CODE_BY_STATUS[status] ?? (status >= 500 ? "SERVER_ERROR" : "HTTP_ERROR");
  let detail = statusText || `Erreur HTTP ${status}`;
  if (typeof body === "object" && body !== null && "detail" in body) {
    const raw = (body as { detail: unknown }).detail;
    detail = typeof raw === "string" ? raw : JSON.stringify(raw);
  }
  return new ApiRequestError(code, detail, status);
}

// ---------------------------------------------------------------- messages communs à tous les écrans

/** API injoignable, trop lente, ou passerelle sans API derrière (502, 503, 504 renvoyés par le proxy de la VM). */
export function isServerUnavailable(error: ApiRequestError): boolean {
  return (
    error.code === CLIENT_ERROR.NETWORK || error.code === CLIENT_ERROR.TIMEOUT || [502, 503, 504].includes(error.status)
  );
}

export const SERVER_UNAVAILABLE_MESSAGE =
  "Le serveur ne répond pas ; il est peut-être en train de démarrer. Réessayez dans une minute.";

/**
 * Message des erreurs qui ne dépendent pas de l'écran (serveur injoignable, configuration, erreur serveur),
 * ou null : chaque écran traduit ensuite ses propres cas (403, 404, 422…).
 */
export function commonErrorMessage(error: ApiRequestError): string | null {
  if (isServerUnavailable(error)) return SERVER_UNAVAILABLE_MESSAGE;
  if (error.code === CLIENT_ERROR.CONFIG) return "Application mal configurée : adresse de l'API manquante ou invalide.";
  if (error.status >= 500) return "Le serveur a rencontré une erreur. Réessayez dans un instant.";
  return null;
}

// ---------------------------------------------------------------- session expirée (401)
let unauthorizedHandler: (() => void) | null = null;

/** Enregistré par l'AuthProvider : appelé quand l'API répond 401 (jeton absent, expiré ou invalide). */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export function handleUnauthorized(): void {
  unauthorizedHandler?.();
}
