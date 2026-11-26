// Implémentation « mock » du client (NEXT_PUBLIC_MOCK=1) : même interface que la vraie API, sans backend.
// Chargée à la demande par api.ts (import dynamique) : en mode réel, ce code et les mots de passe de démo
// ne sont jamais téléchargés par le navigateur.
import type { CommentOut, Program, SeedUser, UserOut, VideoDetail, VideoOut } from "@/types/contracts";
import type { ApiBackend, Token } from "../api-backend";
import { ApiRequestError, CLIENT_ERROR } from "../api-error";
import { commentLength } from "../comments";
import { COMMENT_LIMITS } from "../contract-limits";
import { programItemProblem } from "../program";
import { doneTemplate, mockVideos, seed, seedProgram, usageStats } from "./data";
import {
  addComment,
  addUpload,
  listAddedComments,
  listSavedPrograms,
  listUploads,
  type MockUpload,
  saveProgram,
} from "./state";

/** Réglages du mock ; les tests mettent les délais à 0. */
export const mockSettings = {
  /** Délai simulé de chaque réponse (ms). */
  delayMs: 250,
  /** Durée simulée de l'envoi d'une vidéo (ms). */
  uploadMs: 1500,
  /** Une vidéo envoyée passe « en cours » puis « terminée » après ces délais (ms). */
  processingAfterMs: 6000,
  doneAfterMs: 15000,
  /** Horloge (remplaçable dans les tests). */
  now: () => Date.now(),
};

const TOKEN_PREFIX = "mock-";

const wait = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

async function respond<T>(value: T): Promise<T> {
  await wait(mockSettings.delayMs);
  return structuredClone(value);
}

function toUserOut(user: SeedUser): UserOut {
  return { id: user.id, email: user.email, full_name: user.full_name, role: user.role, active: true };
}

/** Utilisateur du jeton factice « mock-<id> », sinon 401 comme la vraie API. */
function authenticate(token: Token): SeedUser {
  const id = token?.startsWith(TOKEN_PREFIX) ? token.slice(TOKEN_PREFIX.length) : null;
  const user = seed.users.find((u) => u.id === id);
  if (!user) throw new ApiRequestError("UNAUTHORIZED", "Session absente ou expirée", 401);
  return user;
}

/** Statut d'une vidéo envoyée en mode mock, selon le temps écoulé depuis l'envoi. */
function uploadedDetail(upload: MockUpload): VideoDetail {
  const elapsed = mockSettings.now() - Date.parse(upload.uploaded_at);
  const base = { ...upload, comments: [], feedback: [], annotated_video_url: null, analysis: null };
  if (elapsed < mockSettings.processingAfterMs) return { ...base, status: "pending" };
  if (elapsed < mockSettings.doneAfterMs) return { ...base, status: "processing" };
  const done = doneTemplate(upload.exercise);
  // Résultat de l'exemple officiel de l'exercice ; les commentaires du kiné ne concernent pas cette vidéo
  return { ...done, ...upload, status: "done", comments: [] };
}

/** Patients rattachés à un kiné (liens de seed.json), par ordre alphabétique comme GET /kine/patients (M4.5). */
function patientsOf(kineId: string): SeedUser[] {
  const ids = new Set(seed.links?.filter((l) => l.kine_id === kineId).map((l) => l.patient_id));
  return seed.users.filter((u) => ids.has(u.id)).sort((a, b) => a.full_name.localeCompare(b.full_name, "fr"));
}

/** Commentaires des exemples suivis de ceux ajoutés par le kiné dans l'onglet. */
function withAddedComments(video: VideoDetail): VideoDetail {
  const added = listAddedComments().filter((c) => c.video_id === video.id);
  return added.length > 0 ? { ...video, comments: [...(video.comments ?? []), ...added] } : video;
}

/** Vidéos visibles par l'utilisateur, comme le filtre par rôle de GET /videos (M4.6). */
function visibleVideos(user: SeedUser): VideoDetail[] {
  const all = [...listUploads().map(uploadedDetail), ...mockVideos].map(withAddedComments);
  if (user.role === "patient") return all.filter((v) => v.patient_id === user.id);
  if (user.role === "kine") {
    const patients = new Set(patientsOf(user.id).map((p) => p.id));
    return all.filter((v) => patients.has(v.patient_id));
  }
  throw new ApiRequestError("FORBIDDEN", "L'administrateur n'a pas accès aux vidéos", 403);
}

/** Kiné connecté, sinon 403 comme les routes /kine/* et POST /videos/{id}/comments. */
function requireKine(token: Token, detail: string): SeedUser {
  const user = authenticate(token);
  if (user.role !== "kine") throw new ApiRequestError("FORBIDDEN", detail, 403);
  return user;
}

/** Patient du kiné, sinon 404 : l'API ne révèle pas l'existence des patients des autres kinés. */
function ownPatient(kine: SeedUser, patientId: string): SeedUser {
  const patient = patientsOf(kine.id).find((p) => p.id === patientId);
  if (!patient) throw new ApiRequestError("NOT_FOUND", "Patient introuvable", 404);
  return patient;
}

/** Programme actuel : dernier enregistré dans l'onglet, sinon celui de seed.json. */
function currentProgram(patientId: string): Program | null {
  return listSavedPrograms().find((p) => p.patient_id === patientId) ?? seedProgram(patientId);
}

const validationError = (detail: string) => new ApiRequestError("VALIDATION_ERROR", detail, 422);

function summary(video: VideoDetail): VideoOut {
  const { id, patient_id, exercise, status, uploaded_at, duration_s } = video;
  return { id, patient_id, exercise, status, uploaded_at, duration_s };
}

function newId(): string {
  return globalThis.crypto.randomUUID();
}

export const mockApi: ApiBackend = {
  async login({ email, password }) {
    await wait(mockSettings.delayMs);
    const user = seed.users.find((u) => u.email.toLowerCase() === email.trim().toLowerCase() && u.password === password);
    if (!user) throw new ApiRequestError("INVALID_CREDENTIALS", "E-mail ou mot de passe incorrect", 401);
    return { access_token: `${TOKEN_PREFIX}${user.id}`, token_type: "bearer", role: user.role };
  },

  async getMe(token) {
    return respond(toUserOut(authenticate(token)));
  },

  async listVideos(token) {
    // Plus récentes d'abord, comme l'API (M4.6)
    const videos = visibleVideos(authenticate(token))
      .map(summary)
      .sort((a, b) => Date.parse(b.uploaded_at) - Date.parse(a.uploaded_at));
    return respond(videos);
  },

  async listPatients(token) {
    const user = requireKine(token, "Réservé au kinésithérapeute");
    return respond(patientsOf(user.id).map(toUserOut));
  },

  async getVideo(token, id) {
    const user = authenticate(token);
    const video = visibleVideos(user).find((v) => v.id === id);
    if (!video) throw new ApiRequestError("NOT_FOUND", "Vidéo introuvable", 404);
    return respond(video);
  },

  // Le fichier n'est pas conservé : rien n'est écrit en dehors de la mémoire du navigateur
  async uploadVideo(token, _file, exercise, options = {}) {
    const user = authenticate(token);
    if (user.role !== "patient") throw new ApiRequestError("FORBIDDEN", "Seul un patient envoie des vidéos", 403);
    // Même règle que l'API (M4.11) : le kiné prescrit d'abord, le patient se filme ensuite.
    if (!currentProgram(user.id)?.items.some((item) => item.exercise === exercise))
      throw new ApiRequestError(
        "EXERCISE_NOT_IN_PROGRAM",
        "Cet exercice ne fait pas partie de votre programme : demandez-le à votre kinésithérapeute.",
        409,
      );
    // Avancement factice en 10 étapes, annulable comme le vrai envoi
    const steps = 10;
    for (let step = 1; step <= steps; step++) {
      if (options.signal?.aborted) throw new ApiRequestError(CLIENT_ERROR.ABORTED, "Envoi annulé");
      await wait(mockSettings.uploadMs / steps);
      options.onProgress?.(step / steps);
    }
    const upload: MockUpload = {
      id: newId(),
      patient_id: user.id,
      exercise,
      uploaded_at: new Date(mockSettings.now()).toISOString(),
      duration_s: options.durationS ?? null,
    };
    addUpload(upload);
    return summary(uploadedDetail(upload));
  },

  // Ordre des contrôles de FastAPI : session (401), rôle (403), corps de la requête (422), puis ressource (404).
  async addComment(token, videoId, body) {
    const user = requireKine(token, "Seul le kiné commente");
    const length = typeof body.text === "string" ? commentLength(body.text) : -1;
    if (length < COMMENT_LIMITS.min || length > COMMENT_LIMITS.max)
      throw validationError(`text : de ${COMMENT_LIMITS.min} à ${COMMENT_LIMITS.max} caractères`);
    if (!visibleVideos(user).some((v) => v.id === videoId)) throw new ApiRequestError("NOT_FOUND", "Vidéo introuvable", 404);
    const comment: CommentOut = {
      id: newId(),
      video_id: videoId,
      kine_id: user.id,
      text: body.text,
      created_at: new Date(mockSettings.now()).toISOString(),
    };
    addComment(comment);
    return respond(comment);
  },

  async getMyProgram(token) {
    const user = authenticate(token);
    if (user.role !== "patient") throw new ApiRequestError("FORBIDDEN", "Réservé au patient", 403);
    const program = currentProgram(user.id);
    if (!program) throw new ApiRequestError("NOT_FOUND", "Aucun programme", 404);
    return respond(program);
  },

  async updatePatientProgram(token, patientId, items) {
    const kine = requireKine(token, "Seul le kiné modifie un programme");
    if (!Array.isArray(items)) throw validationError("liste de ProgramItem attendue");
    const problem = items.map(programItemProblem).find((p) => p !== null);
    if (problem) throw validationError(problem);
    ownPatient(kine, patientId);
    const program: Program = {
      patient_id: patientId,
      items: items.map((item) => ({ ...item, instructions: item.instructions ?? "" })),
      updated_at: new Date(mockSettings.now()).toISOString(),
    };
    saveProgram(program);
    return respond(program);
  },

  // Pas de route dans C2 v1.0 : le mock répond comme le ferait GET /kine/patients/{id}/program (proposition à M4).
  async getPatientProgram(token, patientId) {
    const kine = requireKine(token, "Réservé au kinésithérapeute");
    ownPatient(kine, patientId);
    const program = currentProgram(patientId);
    return respond(program ? { kind: "program" as const, program } : { kind: "none" as const });
  },

  async getUsage(token) {
    const user = authenticate(token);
    if (user.role !== "admin") throw new ApiRequestError("FORBIDDEN", "Réservé à l'administrateur", 403);
    return respond(usageStats);
  },
};

/** Comptes de démo affichés sur la page de connexion, en mode mock uniquement. */
export function demoAccounts(): { email: string; password: string; full_name: string; role: SeedUser["role"] }[] {
  return seed.users.map(({ email, password, full_name, role }) => ({ email, password, full_name, role }));
}
