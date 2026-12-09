/**
 * Base URL of the backend API.
 *
 * Set `VITE_API_URL` at build time (see `.env.example`); falls back to the
 * local development server.
 */
export const API_URL: string = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(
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
