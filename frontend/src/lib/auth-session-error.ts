import { isJwtExpired } from "@/lib/jwt-expiry";
import { AUTH_TOKEN_KEY } from "@/utils/constants";

/**
 * True when an API failure means the viewer's session is gone — not a
 * recoverable page error.
 *
 * Spring Security returns 403 (Access Denied) for anonymous callers on
 * role-gated admin/brand routes, so we treat 403 without a usable access
 * token the same as 401.
 */
export function isAuthSessionError(error: unknown): boolean {
  if (!error || typeof error !== "object" || !("status" in error)) return false;
  const status = (error as { status?: number }).status;
  if (status === 401) return true;
  if (status === 403 && typeof window !== "undefined") {
    const access = localStorage.getItem(AUTH_TOKEN_KEY);
    return !access || isJwtExpired(access);
  }
  return false;
}
