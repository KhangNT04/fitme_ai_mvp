"use client";

import { useEffect, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useAuthStore } from "@/stores/auth-store";
import { authApi } from "@/services/auth-api";
import { AUTH_SESSION_EXPIRED_EVENT } from "@/lib/auth-events";
import { isJwtExpired } from "@/lib/jwt-expiry";
import { AUTH_REFRESH_KEY } from "@/utils/constants";

/** Where a viewer belongs when their session ran out, per portal. */
function signInPathFor(pathname: string): string {
  if (pathname.startsWith("/admin")) return "/admin/login";
  if (pathname.startsWith("/brand")) return "/brand/login";
  return "/auth/login";
}

/**
 * Consumer routes that still need an account after the session dies.
 * Public flows (AI tư vấn, khám phá, thử mặc…) continue as guest instead of
 * trapping the viewer on a login page they may never have asked for.
 */
function requiresSignInOnExpiry(pathname: string): boolean {
  if (pathname.startsWith("/admin") || pathname.startsWith("/brand")) return true;
  if (pathname.startsWith("/profile")) return true;
  if (pathname.startsWith("/messages")) return true;
  if (pathname.startsWith("/rewards")) return true;
  return false;
}

/**
 * Ends the session the moment it can no longer be renewed.
 *
 * Portal / account pages send the viewer to sign-in. Public consumer pages clear
 * the dead tokens and stay put so Tư vấn AI / Đăng nhập CTAs work again as guest.
 */
export function useSessionExpiryGuard(): void {
  const router = useRouter();
  const pathname = usePathname() ?? "/";
  // Survives effect re-runs, so one expiry never triggers two sign-outs.
  const signingOut = useRef(false);

  useEffect(() => {
    const signOut = async () => {
      if (signingOut.current) return;
      signingOut.current = true;
      // Revoke before clearing: clearing drops the token from storage, which the revoke call needs.
      const refreshToken =
        typeof window !== "undefined" ? localStorage.getItem(AUTH_REFRESH_KEY) : null;
      if (refreshToken) {
        void authApi.revokeRefreshToken(refreshToken).catch(() => undefined);
      }
      // The portal cookies gate the admin/brand routes: they must be gone before the redirect,
      // otherwise the middleware would bounce the viewer straight back to the dashboard.
      await useAuthStore.getState().clearAuth();

      if (!requiresSignInOnExpiry(pathname)) {
        // Guest-capable surface: drop the broken session and reload so CTA chrome resets.
        router.replace(pathname || "/");
        return;
      }

      const target = signInPathFor(pathname);
      // Keep the intended destination so the viewer lands back where they were.
      const redirect = pathname && pathname !== target ? `?redirect=${encodeURIComponent(pathname)}` : "";
      // `expired` lets the sign-in page explain why the viewer was sent here.
      router.replace(`${target}${redirect}${redirect ? "&" : "?"}expired=1`);
    };

    const onExpired = () => {
      void signOut();
    };
    window.addEventListener(AUTH_SESSION_EXPIRED_EVENT, onExpired);

    const checkRefreshExpiry = () => {
      const refreshToken = localStorage.getItem(AUTH_REFRESH_KEY);
      if (!refreshToken) return;
      if (isJwtExpired(refreshToken)) {
        onExpired();
      }
    };

    // Catch already-expired tokens as soon as a portal page mounts (e.g. after a long idle).
    checkRefreshExpiry();

    // A tab left open past the refresh token's lifetime must not keep showing a stale portal.
    const timer = window.setInterval(checkRefreshExpiry, 30_000);

    // Returning to a background tab should log out immediately instead of waiting for the poll.
    const onVisibility = () => {
      if (document.visibilityState === "visible") checkRefreshExpiry();
    };
    document.addEventListener("visibilitychange", onVisibility);

    return () => {
      window.removeEventListener(AUTH_SESSION_EXPIRED_EVENT, onExpired);
      document.removeEventListener("visibilitychange", onVisibility);
      window.clearInterval(timer);
    };
  }, [pathname, router]);
}
