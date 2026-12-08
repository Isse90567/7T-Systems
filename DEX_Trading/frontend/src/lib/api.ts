import { useAuthStore } from "@/stores/auth-store";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8001/api/v1").replace(/\/$/, "");

export interface Pagination {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
}

export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  pagination?: Pagination | null;
}

export class ApiError extends Error {
  code: string;
  status: number;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<ApiEnvelope<T>> {
  const token = useAuthStore.getState().session?.access_token;
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_URL}${path.startsWith("/") ? path : `/${path}`}`, {
    ...init,
    headers,
    cache: "no-store",
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok || payload?.success === false) {
    if (response.status === 401) useAuthStore.getState().clear();
    const error = payload?.error ?? {};
    throw new ApiError(
      response.status,
      error.code ?? "REQUEST_FAILED",
      error.message ?? `Request failed with status ${response.status}.`,
    );
  }
  return payload as ApiEnvelope<T>;
}

export function websocketUrl(): string | null {
  const base = process.env.NEXT_PUBLIC_WS_URL?.replace(/\/$/, "");
  if (base) return `${base}?token=${encodeURIComponent(useAuthStore.getState().session?.access_token ?? "")}`;
  const wsBase = API_URL.replace(/^http/, "ws");
  return `${wsBase}/trading/ws?token=${encodeURIComponent(useAuthStore.getState().session?.access_token ?? "")}`;
}
