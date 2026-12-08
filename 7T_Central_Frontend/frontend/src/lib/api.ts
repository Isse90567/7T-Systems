import { useAuthStore } from "@/stores/auth-store";

export const CORE_API_BASE = `${process.env.NEXT_PUBLIC_CORE_API_URL ?? ""}/api/v1`;

export interface Pagination {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
}

export interface ApiResponse<T> {
  data: T;
  pagination: Pagination | null;
}

export type QueryParams = Record<string, string | number | boolean | undefined | null>;

interface ApiEnvelope<T> {
  success: boolean;
  data?: T;
  pagination?: Pagination | null;
  error?: { code?: string; message?: string };
}

interface ApiFetchOptions {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  params?: QueryParams;
  body?: unknown;
  signal?: AbortSignal;
}

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(message: string, code: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
  }
}

function buildUrl(path: string, params?: QueryParams): string {
  const search = new URLSearchParams();
  Object.entries(params ?? {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  });
  const query = search.toString();
  return `${CORE_API_BASE}${path}${query ? `?${query}` : ""}`;
}

function isEnvelope(payload: unknown): payload is ApiEnvelope<unknown> {
  return typeof payload === "object" && payload !== null && "success" in payload;
}

export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<ApiResponse<T>> {
  const { method = "GET", params, body, signal } = options;
  const token = useAuthStore.getState().session?.access_token;
  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(buildUrl(path, params), {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
      cache: "no-store",
    });
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError") throw error;
    throw new ApiError("Unable to reach the 7T Core API. Check your connection.", "NETWORK_ERROR", 0);
  }

  if (response.status === 204) {
    return { data: undefined as T, pagination: null };
  }

  const payload: unknown = await response.json().catch(() => null);
  if (!isEnvelope(payload)) {
    throw new ApiError("The API returned an unexpected response.", "INVALID_RESPONSE", response.status);
  }
  if (!payload.success || !response.ok) {
    throw new ApiError(
      payload.error?.message ?? "The request could not be completed.",
      payload.error?.code ?? "API_ERROR",
      response.status,
    );
  }
  return { data: payload.data as T, pagination: payload.pagination ?? null };
}
