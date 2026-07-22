import type {
  Chapter,
  ChapterSummary,
  Citation,
  DocumentOut,
  Finding,
  FormattingReport,
  PipelineRun,
  PipelineStep,
  Project,
  ProjectStatusResponse,
  QualityReport,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      ...(init?.body && !(init.body instanceof FormData) ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      // ignore
    }
    throw new Error(`${res.status}: ${detail}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  listProjects: () => request<Project[]>("/api/projects"),
  createProject: (payload: Partial<Project>) =>
    request<Project>("/api/projects", { method: "POST", body: JSON.stringify(payload) }),
  getProject: (id: number) => request<Project>(`/api/projects/${id}`),
  deleteProject: (id: number) => request<void>(`/api/projects/${id}`, { method: "DELETE" }),

  uploadDraft: (id: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<DocumentOut>(`/api/projects/${id}/documents/upload`, { method: "POST", body: form });
  },

  listChapters: (id: number) => request<ChapterSummary[]>(`/api/projects/${id}/chapters`),
  getChapter: (id: number, chapterId: number) => request<Chapter>(`/api/projects/${id}/chapters/${chapterId}`),

  runPipeline: (id: number, steps?: PipelineStep[]) =>
    request<PipelineRun[]>(`/api/projects/${id}/pipeline/run`, {
      method: "POST",
      body: JSON.stringify({ steps: steps ?? null }),
    }),
  getPipelineStatus: (id: number) => request<ProjectStatusResponse>(`/api/projects/${id}/pipeline/status`),

  listFindings: (id: number) => request<Finding[]>(`/api/projects/${id}/findings`),
  resolveFinding: (id: number, findingId: number) =>
    request<Finding>(`/api/projects/${id}/findings/${findingId}/resolve`, { method: "POST" }),

  listCitations: (id: number) => request<Citation[]>(`/api/projects/${id}/citations`),
  updateCitation: (id: number, citationId: number, payload: Partial<Citation>) =>
    request<Citation>(`/api/projects/${id}/citations/${citationId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  getFormattingReport: (id: number) => request<FormattingReport>(`/api/projects/${id}/formatting`),
  getQualityReport: (id: number) => request<QualityReport>(`/api/projects/${id}/quality`),

  listExports: (id: number) => request<DocumentOut[]>(`/api/projects/${id}/exports`),
  downloadUrl: (id: number, kind: string) => `${API_URL}/api/projects/${id}/exports/${kind}/download`,
};

export { API_URL };
