// Implémentation « mock » du client (NEXT_PUBLIC_MOCK=1) : même interface que la vraie API, sans backend.
// Chargée à la demande par api.ts (import dynamique) : en mode réel, ce code et les mots de passe de démo
// ne sont jamais téléchargés par le navigateur.
import type { CommentOut, SeedUser, UserOut, VideoDetail, VideoOut } from "@/types/contracts";
import type { ApiBackend, Token } from "../api-backend";
import { ApiRequestError, CLIENT_ERROR } from "../api-error";
import { doneTemplate, mockVideos, seed, usageStats } from "./data";
import { addUpload, listUploads, type MockUpload } from "./uploads";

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

/** Vidéos visibles par l'utilisateur, comme le filtre par rôle de GET /videos (M4.6). */
function visibleVideos(user: SeedUser): VideoDetail[] {
  const all = [...listUploads().map(uploadedDetail), ...mockVideos];
  if (user.role === "patient") return all.filter((v) => v.patient_id === user.id);
  if (user.role === "kine") {
    const patients = new Set(patientsOf(user.id).map((p) => p.id));
    return all.filter((v) => patients.has(v.patient_id));
  }
  throw new ApiRequestError("FORBIDDEN", "L'administrateur n'a pas accès aux vidéos", 403);
}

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
    const user = authenticate(token);
    if (user.role !== "kine") throw new ApiRequestError("FORBIDDEN", "Réservé au kinésithérapeute", 403);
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

  async addComment(token, videoId, body) {
    const user = authenticate(token);
    if (user.role !== "kine") throw new ApiRequestError("FORBIDDEN", "Seul le kiné commente", 403);
    if (!visibleVideos(user).some((v) => v.id === videoId)) throw new ApiRequestError("NOT_FOUND", "Vidéo introuvable", 404);
    const comment: CommentOut = {
      id: newId(),
      video_id: videoId,
      kine_id: user.id,
      text: body.text,
      created_at: new Date(mockSettings.now()).toISOString(),
    };
    return respond(comment); // non conservé : commentaires complets au Sprint 2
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
