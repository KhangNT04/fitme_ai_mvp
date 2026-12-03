"use client";

import { useCallback } from "react";
import { useRouter } from "next/navigation";
import { sessionApi } from "@/services/session-api";
import { useSessionStore } from "@/stores/session-store";
import { useConsultationStore } from "@/stores/consultation-store";
import { useAuthStore } from "@/stores/auth-store";
import { isJwtExpired } from "@/lib/jwt-expiry";
import { SESSION_STORAGE_KEY, AUTH_TOKEN_KEY, AUTH_REFRESH_KEY } from "@/utils/constants";

function persistSessionToken(token: string): void {
  if (typeof window !== "undefined") {
    localStorage.setItem(SESSION_STORAGE_KEY, token);
  }
}

async function purgeExpiredAuthTokens(): Promise<void> {
  if (typeof window === "undefined") return;
  const access = localStorage.getItem(AUTH_TOKEN_KEY);
  const refresh = localStorage.getItem(AUTH_REFRESH_KEY);
  if (access && isJwtExpired(access) && (!refresh || isJwtExpired(refresh))) {
    // Never block guest CTAs on a hung portal-cookie cleanup.
    await Promise.race([
      useAuthStore.getState().clearAuth(),
      new Promise<void>((resolve) => window.setTimeout(resolve, 1500)),
    ]);
  } else if (access && isJwtExpired(access)) {
    localStorage.removeItem(AUTH_TOKEN_KEY);
  }
}

export function useEnsureSession() {
  const router = useRouter();
  const session = useSessionStore((s) => s.session);
  const setSession = useSessionStore((s) => s.setSession);
  const clearSession = useSessionStore((s) => s.clearSession);
  const setSessionId = useConsultationStore((s) => s.setSessionId);

  const ensureSession = useCallback(async () => {
    await purgeExpiredAuthTokens();

    const createFresh = async () => {
      const newSession = await sessionApi.createAnonymous();
      setSession(newSession);
      setSessionId(newSession.sessionId);
      persistSessionToken(newSession.sessionToken);
      return newSession;
    };

    const existing = useSessionStore.getState().session;
    if (existing?.sessionToken) {
      persistSessionToken(existing.sessionToken);
      try {
        const current = await sessionApi.getCurrent();
        setSession(current);
        setSessionId(current.sessionId);
        persistSessionToken(current.sessionToken);
        return current;
      } catch {
        clearSession();
      }
    }

    const storedToken =
      typeof window !== "undefined" ? localStorage.getItem(SESSION_STORAGE_KEY) : null;
    if (storedToken) {
      try {
        const current = await sessionApi.getCurrent();
        setSession(current);
        setSessionId(current.sessionId);
        persistSessionToken(current.sessionToken);
        return current;
      } catch {
        if (typeof window !== "undefined") {
          localStorage.removeItem(SESSION_STORAGE_KEY);
        }
      }
    }

    try {
      return await createFresh();
    } catch {
      router.push("/");
      return null;
    }
  }, [setSession, clearSession, setSessionId, router]);

  return { ensureSession, session };
}
