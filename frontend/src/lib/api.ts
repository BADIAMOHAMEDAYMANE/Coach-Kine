// Client de l'API (contrat C2). En mode mock, les réponses viennent des exemples officiels des contrats.
import seed from "@/mocks/seed.json";
import videoDetail from "@/mocks/video_detail.json";
import weeklyReport from "@/mocks/webhook_weekly_report.json";
import type { Exercise, TokenResponse, UsageStats, VideoDetail, VideoOut } from "@/types/contracts";
import { API_URL, MOCK } from "./config";

export class ApiRequestError extends Error {
  constructor(
    public readonly code: string,
    detail: string,
  ) {
    super(detail);
  }
}

async function request<T>(path: string, init: RequestInit = {}, token?: string): Promise<T> {
  if (!API_URL) throw new ApiRequestError("CONFIG_ERROR", "NEXT_PUBLIC_API_URL n'est pas définie (voir .env.example)");
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (!res.ok) {
    // Toutes les erreurs de l'API suivent le format ApiError : { code, detail }
    const error = await res.json().catch(() => ({ code: "HTTP_ERROR", detail: res.statusText }));
    throw new ApiRequestError(error.code, error.detail);
  }
  return (await res.json()) as T;
}

// TypeScript type les fichiers JSON largement (string au lieu des valeurs autorisées) : on les ramène au contrat
const mock = <T>(value: unknown): Promise<T> => Promise.resolve(value as T);

export const api = {
  login(email: string, password: string): Promise<TokenResponse> {
    if (MOCK) {
      const user = seed.users.find((u) => u.email === email && u.password === password);
      if (!user) return Promise.reject(new ApiRequestError("INVALID_CREDENTIALS", "E-mail ou mot de passe incorrect"));
      return mock<TokenResponse>({ access_token: `mock-${user.id}`, token_type: "bearer", role: user.role });
    }
    return request<TokenResponse>("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
  },

  listVideos(token: string): Promise<VideoOut[]> {
    if (MOCK) {
      const { id, patient_id, exercise, status, uploaded_at, duration_s } = videoDetail;
      return mock<VideoOut[]>([{ id, patient_id, exercise, status, uploaded_at, duration_s }]);
    }
    return request<VideoOut[]>("/videos", {}, token);
  },

  getVideo(id: string, token: string): Promise<VideoDetail> {
    if (MOCK) return mock<VideoDetail>(videoDetail);
    return request<VideoDetail>(`/videos/${id}`, {}, token);
  },

  /** Envoi direct du navigateur vers l'API, jamais via une route Next.js (règle de portabilité 4). */
  uploadVideo(file: File, exercise: Exercise, token: string): Promise<VideoOut> {
    if (MOCK) return api.listVideos(token).then((videos) => ({ ...videos[0], status: "pending" }));
    const form = new FormData();
    form.append("file", file);
    form.append("exercise", exercise);
    return request<VideoOut>("/videos", { method: "POST", body: form }, token);
  },

  getUsage(token: string): Promise<UsageStats> {
    if (MOCK) return mock<UsageStats>(weeklyReport.stats);
    return request<UsageStats>("/admin/usage", {}, token);
  },
};
