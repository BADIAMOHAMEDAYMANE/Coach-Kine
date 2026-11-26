// Implémentation « réelle » du client : appels à NEXT_PUBLIC_API_URL depuis le navigateur (contrat C2).
import type { CommentOut, Program, TokenResponse, UsageStats, UserOut, VideoDetail, VideoOut } from "@/types/contracts";
import type { ApiBackend, PatientProgram, Token, UploadOptions } from "./api-backend";
import { ApiRequestError, CLIENT_ERROR, toApiRequestError } from "./api-error";
import { API_URL, configProblem } from "./config";

/** Délai au-delà duquel une requête JSON est abandonnée (API endormie, réseau coupé sans erreur immédiate). */
export const REQUEST_TIMEOUT_MS = 20_000;

function url(path: string): string {
  const problem = configProblem(false, API_URL);
  if (problem) throw new ApiRequestError(CLIENT_ERROR.CONFIG, problem);
  return `${API_URL}${path}`;
}

function parseJson(text: string): unknown {
  try {
    return text ? JSON.parse(text) : null;
  } catch {
    return null;
  }
}

async function request<T>(path: string, token: Token, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let res: Response;
  try {
    res = await fetch(url(path), { ...init, headers, signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS) });
  } catch (e) {
    if (e instanceof ApiRequestError) throw e;
    if (e instanceof DOMException && e.name === "TimeoutError")
      throw new ApiRequestError(CLIENT_ERROR.TIMEOUT, "L'API n'a pas répondu à temps");
    throw new ApiRequestError(CLIENT_ERROR.NETWORK, "L'API ne répond pas");
  }
  const body = parseJson(await res.text());
  if (!res.ok) throw toApiRequestError(res.status, body, res.statusText);
  return body as T;
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

/**
 * Envoi multipart direct du navigateur vers l'API (jamais via une route Next.js : Vercel limite à 4,5 Mo).
 * XMLHttpRequest plutôt que fetch : lui seul donne l'avancement de l'envoi (upload.onprogress).
 * Champs « file » et « exercise » : noms à confirmer par M4 (non fixés dans C2).
 */
function uploadWithProgress(token: Token, form: FormData, options: UploadOptions): Promise<VideoOut> {
  return new Promise((resolve, reject) => {
    const target = url("/videos");
    const xhr = new XMLHttpRequest();
    xhr.open("POST", target);
    xhr.setRequestHeader("Accept", "application/json");
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) options.onProgress?.(event.loaded / event.total);
    };
    xhr.onload = () => {
      const body = parseJson(xhr.responseText);
      if (xhr.status >= 200 && xhr.status < 300) resolve(body as VideoOut);
      else reject(toApiRequestError(xhr.status, body, xhr.statusText));
    };
    xhr.onerror = () => reject(new ApiRequestError(CLIENT_ERROR.NETWORK, "L'API ne répond pas"));
    xhr.onabort = () => reject(new ApiRequestError(CLIENT_ERROR.ABORTED, "Envoi annulé"));
    options.signal?.addEventListener("abort", () => xhr.abort(), { once: true });
    xhr.send(form);
  });
}

/**
 * Dernier programme enregistré par le kiné, par session et par patient : C2 v1.0 ne permet pas au kiné de relire
 * un programme. Gardé en mémoire de l'onglet seulement (perdu au rechargement) ; la clé contient le jeton, donc
 * une autre session dans le même onglet ne le voit pas.
 */
const savedPrograms = new Map<string, Program>();
const programKey = (token: Token, patientId: string) => `${token ?? ""}|${patientId}`;

export const httpApi: ApiBackend = {
  login: (body) => request<TokenResponse>("/auth/login", null, json("POST", body)),
  getMe: (token) => request<UserOut>("/me", token),
  listVideos: (token) => request<VideoOut[]>("/videos", token),
  getVideo: (token, id) => request<VideoDetail>(`/videos/${encodeURIComponent(id)}`, token),
  listPatients: (token) => request<UserOut[]>("/kine/patients", token),
  addComment: (token, videoId, body) =>
    request<CommentOut>(`/videos/${encodeURIComponent(videoId)}/comments`, token, json("POST", body)),
  getMyProgram: (token) => request<Program>("/me/program", token),
  async updatePatientProgram(token, patientId, items) {
    const program = await request<Program>(
      `/kine/patients/${encodeURIComponent(patientId)}/program`,
      token,
      json("PUT", items),
    );
    savedPrograms.set(programKey(token, patientId), program);
    return program;
  },
  // À remplacer par request<Program>(`/kine/patients/${id}/program`) (NOT_FOUND → « none ») quand C2 aura la route.
  async getPatientProgram(token, patientId): Promise<PatientProgram> {
    const program = savedPrograms.get(programKey(token, patientId));
    return program ? { kind: "program", program: structuredClone(program) } : { kind: "unknown" };
  },
  getUsage: (token) => request<UsageStats>("/admin/usage", token),
  async uploadVideo(token, file, exercise, options = {}) {
    const form = new FormData();
    form.append("file", file);
    form.append("exercise", exercise);
    return uploadWithProgress(token, form, options);
  },
};
