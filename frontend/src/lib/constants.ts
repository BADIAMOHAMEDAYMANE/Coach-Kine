// Limites des vidéos (contrat C1). Recopient contracts/coach_contracts/conventions.py : ces constantes ne sont
// pas dans le schéma JSON (seuls les modèles le sont), donc pas dans les types générés. À changer ensemble.

/** conventions.MAX_VIDEO_SECONDS */
export const MAX_VIDEO_SECONDS = 60;
/** conventions.MAX_VIDEO_MB (limite par fichier de Supabase Free). 1 Mo = 1024 × 1024 octets (à aligner avec M4). */
export const MAX_VIDEO_MB = 50;
export const MAX_VIDEO_BYTES = MAX_VIDEO_MB * 1024 * 1024;
/** conventions.ACCEPTED_VIDEO_EXTENSIONS */
export const ACCEPTED_VIDEO_EXTENSIONS = [".mp4", ".mov"] as const;
/** Types MIME correspondants (MP4, MOV de l'iPhone). */
export const ACCEPTED_VIDEO_TYPES = ["video/mp4", "video/quicktime"] as const;
/** Attribut `accept` du champ fichier. */
export const VIDEO_ACCEPT = [...ACCEPTED_VIDEO_TYPES, ...ACCEPTED_VIDEO_EXTENSIONS].join(",");
