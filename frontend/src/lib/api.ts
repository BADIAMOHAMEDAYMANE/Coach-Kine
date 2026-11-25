// Client unique de l'API (contrat C2). Les pages et composants n'appellent que `api` : jamais fetch, jamais de JSON.
// Deux implémentations derrière la même interface, choisies par NEXT_PUBLIC_MOCK (figée au build) :
// - réelle (api-http.ts) : NEXT_PUBLIC_API_URL, en-tête Authorization: Bearer, erreurs ApiError ;
// - mock (mock/api-mock.ts) : exemples officiels des contrats, chargé à la demande.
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
import type { ApiBackend, PatientProgram, UploadOptions } from "./api-backend";
import { ApiRequestError, handleUnauthorized } from "./api-error";
import { httpApi } from "./api-http";
import { readSession } from "./session";

export { ApiRequestError, CLIENT_ERROR, setUnauthorizedHandler } from "./api-error";
export type { PatientProgram, UploadOptions } from "./api-backend";

function backend(): Promise<ApiBackend> {
  // Variable lue ici et non via MOCK (config.ts) : Next.js la remplace par sa valeur au build, le test devient
  // constant et, en mode réel, l'import du mock (et des mots de passe de démo) disparaît du build.
  return process.env.NEXT_PUBLIC_MOCK === "1"
    ? import("./mock/api-mock").then((m) => m.mockApi)
    : Promise.resolve(httpApi);
}

const sessionToken = (): string | null => readSession()?.token ?? null;

/** Exécute un appel ; un 401 (hors connexion) signale une session expirée à l'AuthProvider. */
async function call<T>(run: (b: ApiBackend) => Promise<T>, isLogin = false): Promise<T> {
  const b = await backend();
  try {
    return await run(b);
  } catch (e) {
    if (!isLogin && e instanceof ApiRequestError && e.status === 401) handleUnauthorized();
    throw e;
  }
}

export const api = {
  /** POST /auth/login */
  login: (body: LoginRequest): Promise<TokenResponse> => call((b) => b.login(body), true),

  /** GET /me ; `token` sert juste après la connexion, avant l'enregistrement de la session. */
  getMe: (token?: string): Promise<UserOut> => call((b) => b.getMe(token ?? sessionToken())),

  /** POST /videos (patient, multipart), envoyé directement par le navigateur → VideoOut au statut pending. */
  uploadVideo: (file: File, exercise: Exercise, options?: UploadOptions): Promise<VideoOut> =>
    call((b) => b.uploadVideo(sessionToken(), file, exercise, options)),

  /** GET /videos (filtré par rôle côté API) */
  listVideos: (): Promise<VideoOut[]> => call((b) => b.listVideos(sessionToken())),

  /** GET /videos/{id} → VideoOut + analyse, feedback, vidéo annotée, commentaires */
  getVideo: (id: string): Promise<VideoDetail> => call((b) => b.getVideo(sessionToken(), id)),

  /** GET /kine/patients (kiné : ses patients uniquement, vérifié par l'API) */
  listPatients: (): Promise<UserOut[]> => call((b) => b.listPatients(sessionToken())),

  /** POST /videos/{id}/comments (kiné : vidéos de ses patients uniquement, vérifié par l'API) → CommentOut */
  addComment: (videoId: string, body: CommentIn): Promise<CommentOut> =>
    call((b) => b.addComment(sessionToken(), videoId, body)),

  /** GET /me/program (patient) → Program ; NOT_FOUND s'il n'a pas encore de programme */
  getMyProgram: (): Promise<Program> => call((b) => b.getMyProgram(sessionToken())),

  /** PUT /kine/patients/{id}/program (kiné) : remplace tout le programme → Program */
  updatePatientProgram: (patientId: string, items: ProgramItem[]): Promise<Program> =>
    call((b) => b.updatePatientProgram(sessionToken(), patientId, items)),

  /**
   * Programme actuel d'un patient, pour le kiné. Aucune route dans C2 v1.0 : mock = programme du mock ; réel =
   * dernier programme enregistré dans cet onglet, sinon `unknown`. Seule fonction à changer quand M4 ajoutera
   * GET /kine/patients/{id}/program.
   */
  getPatientProgram: (patientId: string): Promise<PatientProgram> =>
    call((b) => b.getPatientProgram(sessionToken(), patientId)),

  /** GET /admin/usage (admin : statistiques agrégées uniquement) */
  getUsage: (): Promise<UsageStats> => call((b) => b.getUsage(sessionToken())),
};
