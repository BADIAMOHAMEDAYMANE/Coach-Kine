// Règles de la connexion, sans React : validation du formulaire, messages d'erreur, espace de chaque rôle.
import type { Role } from "@/types/contracts";
import { ApiRequestError, commonErrorMessage } from "./api-error";

/** Même règle que EMAIL_PATTERN de contracts/coach_contracts/api.py (LoginRequest). */
const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
/** LoginRequest.password : min_length=8 (C2). */
export const MIN_PASSWORD_LENGTH = 8;

/** Espace de chaque rôle (routes séparées). */
export const ROLE_HOME: Record<Role, string> = {
  patient: "/patient",
  kine: "/kine",
  admin: "/admin",
};

export interface CredentialErrors {
  email?: string;
  password?: string;
}

export function validateCredentials(email: string, password: string): CredentialErrors {
  const errors: CredentialErrors = {};
  if (!email.trim()) errors.email = "Saisissez votre adresse e-mail.";
  else if (!EMAIL_PATTERN.test(email.trim())) errors.email = "Adresse e-mail invalide (exemple : nom@domaine.fr).";
  if (!password) errors.password = "Saisissez votre mot de passe.";
  else if (password.length < MIN_PASSWORD_LENGTH)
    errors.password = `Le mot de passe contient au moins ${MIN_PASSWORD_LENGTH} caractères.`;
  return errors;
}

/** Codes d'un compte désactivé : C2 ne fixe pas la liste (à confirmer par M4), on accepte les plus probables. */
const DISABLED_CODES = new Set(["ACCOUNT_DISABLED", "INACTIVE_USER", "USER_INACTIVE"]);

/** Code levé par le frontend quand GET /me renvoie active = false. */
export const ACCOUNT_DISABLED = "ACCOUNT_DISABLED";

/** Message français affiché sous le formulaire de connexion. */
export function loginErrorMessage(error: unknown): string {
  if (!(error instanceof ApiRequestError)) return "Connexion impossible. Réessayez dans un instant.";
  if (DISABLED_CODES.has(error.code) || error.status === 403)
    return "Ce compte est désactivé. Contactez votre kinésithérapeute ou l'administrateur.";
  // 422 : l'API refuse aussi un mot de passe de moins de 8 caractères (LoginRequest) ; même message qu'un mauvais
  // mot de passe, pour ne rien révéler des règles des comptes.
  if (error.status === 401 || error.status === 422 || error.code === "INVALID_CREDENTIALS")
    return "E-mail ou mot de passe incorrect.";
  return commonErrorMessage(error) ?? `Connexion impossible : ${error.detail}`;
}
