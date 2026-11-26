import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { formatUserErrorMessage } from "@/lib/user-error-message";
import { isJwtExpired } from "@/lib/jwt-expiry";
import { emitAuthClear, emitAuthDropAccess, emitAuthSessionExpired, emitAuthTokensRefreshed } from "@/lib/auth-events";
import { API_URL, SESSION_STORAGE_KEY, AUTH_TOKEN_KEY, AUTH_REFRESH_KEY } from "@/utils/constants";
import { emitBootstrapRecovered, emitBootstrapTransient } from "@/lib/api-bootstrap-events";
import { isTransientBootstrapError } from "@/lib/api-transient-error";

export interface ApiError {
  message: string;
  code?: string;
  status?: number;
}

export interface ApiResponse<T> {
  success: boolean;
  data: T;
  error?: string;
  errorCode?: string;
  message?: string;
}

interface BackendAuthResponse {
  userId: string;
  email: string;
  displayName: string;
  role: string;
  accessToken: string;
  refreshToken: string;
  emailVerified: boolean;
}

const apiClient = axios.create({
  baseURL: API_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 30000,
});

let refreshPromise: Promise<string | null> | null = null;

/** First minutes after load: surface 502/503/timeout on the bootstrap wake overlay. */
const BOOTSTRAP_WINDOW_MS = 3 * 60 * 1000;
const bootstrapStartedAt =
  typeof performance !== "undefined" ? performance.timeOrigin + performance.now() : Date.now();

function inBootstrapWindow(): boolean {
  const now = typeof performance !== "undefined" ? performance.timeOrigin + performance.now() : Date.now();
  return now - bootstrapStartedAt < BOOTSTRAP_WINDOW_MS;
}

function notifyBootstrapOutcome(error: unknown): void {
  if (typeof window === "undefined" || !inBootstrapWindow()) return;
  if (isTransientBootstrapError(error)) {
    emitBootstrapTransient();
  }
}

function clearAuthTokens(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(AUTH_TOKEN_KEY);
  localStorage.removeItem(AUTH_REFRESH_KEY);
  emitAuthClear();
}

async function refreshAccessToken(): Promise<string | null> {
  if (typeof window === "undefined") return null;
  const refreshToken = localStorage.getItem(AUTH_REFRESH_KEY);
  if (!refreshToken || isJwtExpired(refreshToken)) {
    clearAuthTokens();
    emitAuthSessionExpired();
    return null;
  }

  try {
    const res = await axios.post<ApiResponse<BackendAuthResponse>>(
      `${API_URL}/auth/refresh-token`,
      { refreshToken },
      { headers: { "Content-Type": "application/json" }, timeout: 30000 }
    );
    const data = res.data?.data ?? res.data;
    if (data && "accessToken" in data) {
      localStorage.setItem(AUTH_TOKEN_KEY, data.accessToken);
      localStorage.setItem(AUTH_REFRESH_KEY, data.refreshToken);
      emitAuthTokensRefreshed({ accessToken: data.accessToken, refreshToken: data.refreshToken });
      return data.accessToken;
    }
  } catch (error) {
    // Refresh tokens are single-use: another tab may have rotated this one a moment ago.
    const latestRefresh = localStorage.getItem(AUTH_REFRESH_KEY);
    const latestAccess = localStorage.getItem(AUTH_TOKEN_KEY);
    if (latestRefresh && latestRefresh !== refreshToken && latestAccess && !isJwtExpired(latestAccess)) {
      return latestAccess;
    }
    // Network errors, timeouts and 5xx (e.g. backend cold start) must not log the user out.
    if (isRefreshTokenRejected(error)) {
      clearAuthTokens();
      emitAuthSessionExpired();
    }
  }
  return null;
}

function isRefreshTokenRejected(error: unknown): boolean {
  if (!axios.isAxiosError(error)) return false;
  const status = error.response?.status;
  return status === 400 || status === 401;
}

/** Shared single-flight refresh so parallel requests share one token rotation. */
function enqueueRefresh(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = refreshAccessToken().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

/**
 * Role-gated admin/brand routes return 403 for anonymous callers (Spring default),
 * not 401. Retry refresh only when the access token is already gone/expired and a
 * refresh token still exists — never on a real permission denial while logged in.
 */
function shouldAttemptTokenRefresh(
  error: AxiosError,
  originalRequest: (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined,
): boolean {
  if (!originalRequest || originalRequest._retry) return false;
  const url = originalRequest.url ?? "";
  if (url.includes("/auth/refresh-token") || url.includes("/auth/login")) return false;

  const status = error.response?.status;
  if (status === 401) return true;
  if (status === 403 && typeof window !== "undefined") {
    const access = localStorage.getItem(AUTH_TOKEN_KEY);
    const refresh = localStorage.getItem(AUTH_REFRESH_KEY);
    const accessUnusable = !access || isJwtExpired(access);
    return accessUnusable && Boolean(refresh);
  }
  return false;
}

apiClient.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  if (typeof window !== "undefined") {
    const sessionToken = localStorage.getItem(SESSION_STORAGE_KEY);
    let accessToken = localStorage.getItem(AUTH_TOKEN_KEY);

    if (accessToken && isJwtExpired(accessToken)) {
      // Drop expired bearer so anonymous session can still authenticate the request.
      localStorage.removeItem(AUTH_TOKEN_KEY);
      accessToken = null;
      emitAuthDropAccess();

      // Renew before the call when possible — avoids a 403 on role-gated routes
      // that Spring answers with Access Denied instead of 401 for anonymous callers.
      const refreshToken = localStorage.getItem(AUTH_REFRESH_KEY);
      if (refreshToken && !isJwtExpired(refreshToken)) {
        const renewed = await enqueueRefresh();
        if (renewed) accessToken = renewed;
      }
    }

    if (sessionToken) {
      config.headers["X-Anonymous-Session"] = sessionToken;
    }
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => {
    if (inBootstrapWindow()) {
      emitBootstrapRecovered();
    }
    return response;
  },
  async (error: AxiosError<ApiResponse<unknown>>) => {
    notifyBootstrapOutcome(error);
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    if (shouldAttemptTokenRefresh(error, originalRequest)) {
      originalRequest._retry = true;
      const newToken = await enqueueRefresh();
      if (newToken) {
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(originalRequest);
      }
    }

    const status = error.response?.status;
    const rawMessage =
      (error.response?.data as ApiResponse<unknown>)?.error ||
      error.response?.data?.message ||
      error.message;
    const message = formatUserErrorMessage(rawMessage, status);
    const code = (error.response?.data as ApiResponse<unknown> | undefined)?.errorCode;
    return Promise.reject({ message, status, ...(code ? { code } : {}) } as ApiError);
  }
);

/** Backend `ApiResponse.errorCode` (e.g. FITKEN_INSUFFICIENT, LOGIN_REQUIRED, INVALID_PURCHASE_URL). */
export function getApiErrorCode(error: unknown): string | undefined {
  if (error && typeof error === "object" && "code" in error) {
    const code = (error as { code?: unknown }).code;
    return typeof code === "string" ? code : undefined;
  }
  return undefined;
}

export function unwrap<T>(response: { data: ApiResponse<T> | T }): T {
  const data = response.data;
  if (data && typeof data === "object" && "success" in data && "data" in data) {
    return (data as ApiResponse<T>).data;
  }
  return data as T;
}

export default apiClient;
