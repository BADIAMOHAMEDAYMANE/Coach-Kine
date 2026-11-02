// Configuration lue dans les variables d'environnement : jamais d'adresse écrite en dur (règle de portabilité 1).
// Attention : les variables NEXT_PUBLIC_* sont figées au moment du build.

/** Adresse de l'API. Plan 1 (VM) : "/api" (même domaine, via Caddy). Plan 2 : URL du Space Hugging Face. */
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** 1 = réponses lues dans les exemples des contrats, sans backend (Sprints 1 et 2). */
export const MOCK = process.env.NEXT_PUBLIC_MOCK === "1";
