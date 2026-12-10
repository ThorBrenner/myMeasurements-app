/**
 * Base URL of the backend API.
 *
 * Set `VITE_API_URL` at build time (see `.env.example`); falls back to the
 * local development server.
 */
export const API_URL: string = (import.meta.env.VITE_API_URL ?? "http://localhost:8001").replace(
  /\/$/,
  "",
);

/** Fired on `window` when the API no longer accepts the stored token. */
export const SESSION_EXPIRED_EVENT = "session-expired";

/** A request the API refused, or that never reached it (`status` 0). */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "DELETE";
  /** Sent as a JSON body. */
  json?: unknown;
  /** Sent as `multipart/form-data`. */
  form?: FormData;
  /** Send the stored token. Turn off for login and registration. */
  auth?: boolean;
  signal?: AbortSignal;
  /** Message used when the response carries no readable one. */
  fallback?: string;
}

/**
 * Extract a readable message from an unknown thrown value.
 * @param error - Value caught in a `catch` block.
 * @returns The error message, or a generic fallback.
 */
export function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Unknown error";
}

async function readApiError(response: Response, fallback: string): Promise<string> {
  const body = await response.json().catch(() => null);
  const detail: unknown = body?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && typeof detail[0]?.msg === "string") return detail[0].msg;
  return fallback;
}

/**
 * Call the API. Every request of the application goes through here.
 * @param path - Route starting with `/`.
 * @param options - Method, body and authentication.
 * @returns The decoded response, or `undefined` for an empty one.
 * @throws ApiError when the API refuses the request or cannot be reached.
 */
export async function apiRequest<T = void>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", json, form, auth = true, signal, fallback = "Request failed" } = options;
  const token = auth ? localStorage.getItem("token") : null;
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (json !== undefined) headers["Content-Type"] = "application/json";

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: form ?? (json === undefined ? undefined : JSON.stringify(json)),
      signal,
    });
  } catch {
    throw new ApiError("Could not reach the server", 0);
  }

  if (!response.ok) {
    if (response.status === 401 && token) window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
    throw new ApiError(await readApiError(response, fallback), response.status);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}
