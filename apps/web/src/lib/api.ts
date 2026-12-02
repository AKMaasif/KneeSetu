import type { CarePlan, CaseFile, CaseSummary, User } from "./types";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function api<T>(path: string, options: RequestInit = {}, token?: string | null): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const response = await fetch(`/api${path}`, { ...options, headers });
  if (!response.ok) {
    let detail = response.statusText || "Request failed";
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") {
        detail = body.detail;
      }
    } catch {
      /* keep the status text */
    }
    throw new ApiError(response.status, detail);
  }
  return (await response.json()) as T;
}

export function login(email: string, password: string) {
  return api<{ token: string; user: User }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function register(body: { name: string; email: string; password: string; language: string }) {
  return api<{ token: string; user: User }>("/auth/register", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function currentCase(token: string) {
  return api<CaseFile>("/cases/current", {}, token);
}

export function openCase(token: string) {
  return api<CaseFile>("/cases", { method: "POST" }, token);
}

export function doctorQueue(token: string, query: { status?: string; q?: string }) {
  const params = new URLSearchParams();
  if (query.status) params.set("status", query.status);
  if (query.q) params.set("q", query.q);
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return api<{ cases: CaseSummary[] }>(`/doctor/cases${suffix}`, {}, token);
}

export function doctorCase(token: string, id: string) {
  return api<CaseFile>(`/doctor/cases/${id}`, {}, token);
}

export function planPreview(token: string, id: string, grade: number) {
  return api<CarePlan>(`/doctor/cases/${id}/plan-preview?grade=${grade}`, {}, token);
}

export async function authedBlob(path: string, token: string): Promise<string> {
  const response = await fetch(`/api${path}`, { headers: { Authorization: `Bearer ${token}` } });
  if (!response.ok) {
    throw new ApiError(response.status, "File not found");
  }
  const blob = await response.blob();
  return URL.createObjectURL(blob);
}
