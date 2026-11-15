// Configuration lue dans les variables d'environnement : jamais d'adresse écrite en dur (AGENTS.md, C1).
// Attention : les variables NEXT_PUBLIC_* sont figées au moment du build (Vercel, Docker).

/**
 * Adresse de l'API, sans « / » final. Vide si la variable n'est pas définie : en mode réel,
 * le client de l'API renvoie alors une erreur claire au lieu d'appeler une adresse devinée.
 */
export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/+$/, "");

/** 1 = réponses lues dans les exemples des contrats, sans backend (Sprints 1 et 2). */
export const MOCK = process.env.NEXT_PUBLIC_MOCK === "1";
