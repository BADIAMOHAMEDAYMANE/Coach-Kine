// Interface commune aux deux implémentations du client (vraie API et mock). Les pages n'utilisent que `api` (api.ts).
import type {
  CommentIn,
  CommentOut,
  Exercise,
  LoginRequest,
  TokenResponse,
  UsageStats,
  UserOut,
  VideoDetail,
  VideoOut,
} from "@/types/contracts";

/** Jeton de la session, ou null si l'utilisateur n'est pas connecté (réponse 401). */
export type Token = string | null;

export interface UploadOptions {
  /** Avancement de l'envoi, entre 0 et 1. */
  onProgress?: (fraction: number) => void;
  /** Permet d'annuler l'envoi (erreur ABORTED). */
  signal?: AbortSignal;
  /** Durée mesurée dans le navigateur avant l'envoi (utilisée seulement par le mock). */
  durationS?: number;
}

/** Routes du contrat C2 utilisées par le frontend. */
export interface ApiBackend {
  login(body: LoginRequest): Promise<TokenResponse>;
  getMe(token: Token): Promise<UserOut>;
  uploadVideo(token: Token, file: File, exercise: Exercise, options?: UploadOptions): Promise<VideoOut>;
  listVideos(token: Token): Promise<VideoOut[]>;
  getVideo(token: Token, id: string): Promise<VideoDetail>;
  /** Kiné : patients qui lui sont rattachés (GET /kine/patients). */
  listPatients(token: Token): Promise<UserOut[]>;
  // Sprint 2 (espaces kiné et admin) : signatures déjà conformes à C2
  addComment(token: Token, videoId: string, body: CommentIn): Promise<CommentOut>;
  getUsage(token: Token): Promise<UsageStats>;
}
