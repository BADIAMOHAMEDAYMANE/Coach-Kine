// Mise en forme française des nombres, durées et dates (C1 : dates en UTC, affichées en heure locale).

const decimal = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 });

/** 24.5 → « 24,5 s » ; 75 → « 1 min 15 s ». */
export function formatDuration(seconds: number): string {
  if (seconds < 60) return `${decimal.format(seconds)} s`;
  const minutes = Math.floor(seconds / 60);
  const rest = Math.round(seconds - minutes * 60);
  return rest ? `${minutes} min ${rest} s` : `${minutes} min`;
}

/** Instant dans une vidéo : 5.1 → « 5,1 s ». */
export function formatSeconds(seconds: number): string {
  return `${decimal.format(seconds)} s`;
}

/** Taille d'un fichier en Mo (1 Mo = 1024 × 1024 octets, comme MAX_VIDEO_MB), en Ko sous 1 Mo. */
export function formatMegabytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} Ko`;
  return `${decimal.format(bytes / (1024 * 1024))} Mo`;
}

const dateTime = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long", timeStyle: "short" });

const shortDate = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short", year: "numeric" });

/** « 2026-11-12T14:03:00Z » → « 12 nov. 2026 » (fuseau du navigateur). */
export function formatDate(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : shortDate.format(date);
}

/** « 2026-11-12T14:03:00Z » → « 12 novembre 2026 à 15:03 » (fuseau du navigateur). */
export function formatDateTime(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : dateTime.format(date);
}

/** Initiales d'un nom : « Patient Un » → « PU » ; « Kiné » → « K ». */
export function initials(name: string): string {
  const words = name.trim().split(/\s+/).filter(Boolean);
  const letters = words.length > 1 ? [words[0], words.at(-1) ?? ""] : words;
  return letters.map((w) => w.charAt(0).toLocaleUpperCase("fr")).join("") || "?";
}
