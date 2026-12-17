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

const dayLong = new Intl.DateTimeFormat("fr-FR", { weekday: "long", day: "numeric", month: "long" });

/** « 2026-11-12T14:03:00Z » → « jeudi 12 novembre » (fuseau du navigateur), pour le titre d'une séance. */
export function formatDayLong(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : dayLong.format(date);
}

const timeOfDay = new Intl.DateTimeFormat("fr-FR", { hour: "numeric", minute: "2-digit" });

/** « 2026-11-12T16:42:00Z » → « 17 h 42 » (fuseau du navigateur). */
export function formatTime(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : timeOfDay.format(date).replace(":", " h ");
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

const dayMonth = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long" });
const dayMonthYear = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", year: "numeric" });

/**
 * Jour du calendrier « AAAA-MM-JJ » (C2 : `date`, sans heure ni fuseau) → « 19 octobre » ou « 19 octobre 2026 ».
 * Lu comme une date locale : pas de décalage d'un jour selon le fuseau.
 */
export function formatDay(day: string, withYear = false): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day);
  if (!match) return day;
  const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
  return (withYear ? dayMonthYear : dayMonth).format(date);
}
