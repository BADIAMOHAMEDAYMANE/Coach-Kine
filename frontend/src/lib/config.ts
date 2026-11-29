// Configuration lue dans les variables d'environnement : jamais d'adresse écrite en dur (AGENTS.md, C1).
// Attention : les variables NEXT_PUBLIC_* sont figées au moment du build (Vercel, Docker).

/** Retire les « / » finaux, en un seul passage (sans expression régulière, donc sans retour arrière). */
export function withoutTrailingSlashes(url: string): string {
  let end = url.length;
  while (end > 0 && url[end - 1] === "/") end--;
  return url.slice(0, end);
}

/**
 * Adresse de l'API, sans « / » final. Vide si la variable n'est pas définie : en mode réel,
 * le client de l'API renvoie alors une erreur claire au lieu d'appeler une adresse devinée.
 */
export const API_URL = withoutTrailingSlashes(process.env.NEXT_PUBLIC_API_URL ?? "");

/** 1 = réponses lues dans les exemples des contrats, sans backend (plan B des démonstrations). */
export const MOCK = process.env.NEXT_PUBLIC_MOCK === "1";

/** Adresse d'API utilisable : http(s) absolue, sans identifiants. */
export function isValidApiUrl(url: string): boolean {
  try {
    const parsed = new URL(url);
    return (parsed.protocol === "http:" || parsed.protocol === "https:") && !parsed.username && !parsed.password;
  } catch {
    return false;
  }
}

/** Machine locale : seul cas où une API en clair (sans TLS) est acceptée (développement). */
function isLocalMachine(url: string): boolean {
  const host = new URL(url).hostname;
  return host === "localhost" || host === "[::1]" || /^127(?:\.\d{1,3}){3}$/.test(host);
}

/**
 * Problème de configuration à montrer tout de suite (bandeau), ou null. Seul le mode réel a besoin d'une adresse :
 * le mode démo fonctionne sans. Hors machine locale, l'API doit être en HTTPS : une page servie en HTTPS (Vercel)
 * ne peut pas appeler une API en clair (le navigateur bloque le « contenu mixte »).
 */
export function configProblem(mock: boolean = MOCK, apiUrl: string = API_URL): string | null {
  if (mock) return null;
  if (!apiUrl)
    return "Configuration incomplète : NEXT_PUBLIC_API_URL est vide alors que NEXT_PUBLIC_MOCK=0. Renseignez l'adresse de l'API puis relancez le build (voir frontend/.env.example).";
  if (!isValidApiUrl(apiUrl))
    return `Configuration invalide : NEXT_PUBLIC_API_URL (« ${apiUrl} ») doit être une adresse http:// ou https:// complète.`;
  if (new URL(apiUrl).protocol !== "https:" && !isLocalMachine(apiUrl))
    return `Configuration invalide : NEXT_PUBLIC_API_URL (« ${apiUrl} ») doit commencer par https:// ; le navigateur bloque les appels en clair depuis une page HTTPS.`;
  return null;
}
