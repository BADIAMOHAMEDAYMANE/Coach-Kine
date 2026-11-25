// Interface commune aux deux implémentations du client (vraie API et mock). Les pages n'utilisent que `api` (api.ts).
import type {
  CommentIn,
  CommentOut,
  Exercise,
  LoginRequest,
  Program,
  ProgramItem,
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

/**
 * Programme d'un patient tel que le kiné peut le connaître. C2 v1.0 n'a pas de route de lecture côté kiné
 * (seulement PUT /kine/patients/{id}/program) : `unknown` signifie « programme actuel illisible ».
 */
export type PatientProgram =
  | { kind: "program"; program: Program }
  | { kind: "none" }
  | { kind: "unknown" };

/** Routes du contrat C2 utilisées par le frontend. */
export interface ApiBackend {
  login(body: LoginRequest): Promise<TokenResponse>;
  getMe(token: Token): Promise<UserOut>;
  uploadVideo(token: Token, file: File, exercise: Exercise, options?: UploadOptions): Promise<VideoOut>;
  listVideos(token: Token): Promise<VideoOut[]>;
  getVideo(token: Token, id: string): Promise<VideoDetail>;
  /** Kiné : patients qui lui sont rattachés (GET /kine/patients). */
  listPatients(token: Token): Promise<UserOut[]>;
  /** Kiné : commentaire sur une vidéo d'un de ses patients (POST /videos/{id}/comments). */
  addComment(token: Token, videoId: string, body: CommentIn): Promise<CommentOut>;
  /** Patient : son programme (GET /me/program) ; NOT_FOUND s'il n'en a pas. */
  getMyProgram(token: Token): Promise<Program>;
  /** Kiné : remplace tout le programme d'un de ses patients (PUT /kine/patients/{id}/program). */
  updatePatientProgram(token: Token, patientId: string, items: ProgramItem[]): Promise<Program>;
  /**
   * Kiné : programme actuel d'un patient. Pas de route dans C2 v1.0 : seul endroit à brancher sur
   * GET /kine/patients/{id}/program le jour où M4 l'ajoute (voir docs/obstacles-et-decisions.md).
   */
  getPatientProgram(token: Token, patientId: string): Promise<PatientProgram>;
  getUsage(token: Token): Promise<UsageStats>;
}
