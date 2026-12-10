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

/**
 * Extract a readable message from an unknown thrown value.
 * @param error - Value caught in a `catch` block.
 * @returns The error message, or a generic fallback.
 */
export function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Unknown error";
}

/**
 * Read the message of a failed API response.
 * @param response - Response with a non-2xx status.
 * @param fallback - Used when the body carries no readable `detail`.
 * @returns The `detail` string, or the first validation message.
 */
export async function readApiError(response: Response, fallback: string): Promise<string> {
  const body = await response.json().catch(() => null);
  const detail: unknown = body?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && typeof detail[0]?.msg === "string") return detail[0].msg;
  return fallback;
}
