import axios, { AxiosError, type AxiosAdapter, type InternalAxiosRequestConfig } from "axios";
import { afterEach, beforeEach, describe, expect, it, vi, type Mock } from "vitest";
import apiClient, { unwrap, type ApiResponse } from "./api-client";
import { AUTH_CLEAR_EVENT, AUTH_SESSION_EXPIRED_EVENT } from "@/lib/auth-events";
import { AUTH_REFRESH_KEY, AUTH_TOKEN_KEY } from "@/utils/constants";

function mockJwt(expiresInSeconds = 3600): string {
  const header = btoa(JSON.stringify({ alg: "HS256", typ: "JWT" }));
  const payload = btoa(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + expiresInSeconds }));
  return `${header}.${payload}.signature`;
}

function httpError(status: number, config: InternalAxiosRequestConfig = { headers: new axios.AxiosHeaders() }) {
  return new AxiosError("Request failed", "ERR_BAD_RESPONSE", config, null, {
    status,
    statusText: "",
    headers: {},
    config,
    data: { success: false, error: "boom" },
  });
}

describe("unwrap", () => {
  it("extracts data from ApiResponse wrapper", () => {
    const payload = { id: "rec-1", title: "Casual look" };
    const response = {
      data: {
        success: true,
        data: payload,
      } satisfies ApiResponse<typeof payload>,
    };

    expect(unwrap(response)).toEqual(payload);
  });

  it("returns raw data when not wrapped in ApiResponse", () => {
    const payload = { id: "rec-2", title: "Office look" };
    const response = { data: payload };

    expect(unwrap(response)).toEqual(payload);
  });
});

describe("apiClient token refresh", () => {
  const originalAdapter = apiClient.defaults.adapter;
  const unauthorizedAdapter: AxiosAdapter = async (config) => {
    throw httpError(401, config);
  };
  let accessToken: string;
  let refreshToken: string;
  let clearListener: Mock<() => void>;

  beforeEach(() => {
    localStorage.clear();
    accessToken = mockJwt();
    refreshToken = mockJwt(7200);
    localStorage.setItem(AUTH_TOKEN_KEY, accessToken);
    localStorage.setItem(AUTH_REFRESH_KEY, refreshToken);
    apiClient.defaults.adapter = unauthorizedAdapter;
    clearListener = vi.fn<() => void>();
    window.addEventListener(AUTH_CLEAR_EVENT, clearListener);
  });

  afterEach(() => {
    apiClient.defaults.adapter = originalAdapter;
    window.removeEventListener(AUTH_CLEAR_EVENT, clearListener);
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it.each([400, 401])("clears tokens when refresh endpoint rejects with %i", async (status) => {
    vi.spyOn(axios, "post").mockRejectedValue(httpError(status));

    await expect(apiClient.get("/me")).rejects.toMatchObject({ status: 401 });

    expect(localStorage.getItem(AUTH_TOKEN_KEY)).toBeNull();
    expect(localStorage.getItem(AUTH_REFRESH_KEY)).toBeNull();
    expect(clearListener).toHaveBeenCalledTimes(1);
  });

  it("announces the expired session so the viewer is sent to the sign-in page", async () => {
    const expiredListener = vi.fn<() => void>();
    window.addEventListener(AUTH_SESSION_EXPIRED_EVENT, expiredListener);
    vi.spyOn(axios, "post").mockRejectedValue(httpError(401));

    await expect(apiClient.get("/me")).rejects.toMatchObject({ status: 401 });

    expect(expiredListener).toHaveBeenCalledTimes(1);
    window.removeEventListener(AUTH_SESSION_EXPIRED_EVENT, expiredListener);
  });

  it("announces the expired session when the refresh token is already expired", async () => {
    const expiredListener = vi.fn<() => void>();
    window.addEventListener(AUTH_SESSION_EXPIRED_EVENT, expiredListener);
    localStorage.setItem(AUTH_REFRESH_KEY, mockJwt(-60));

    await expect(apiClient.get("/me")).rejects.toMatchObject({ status: 401 });

    expect(expiredListener).toHaveBeenCalledTimes(1);
    window.removeEventListener(AUTH_SESSION_EXPIRED_EVENT, expiredListener);
  });

  it("keeps the session on a transient failure and does not announce an expiry", async () => {
    const expiredListener = vi.fn<() => void>();
    window.addEventListener(AUTH_SESSION_EXPIRED_EVENT, expiredListener);
    vi.spyOn(axios, "post").mockRejectedValue(httpError(503));

    await expect(apiClient.get("/me")).rejects.toMatchObject({ status: 401 });

    expect(expiredListener).not.toHaveBeenCalled();
    window.removeEventListener(AUTH_SESSION_EXPIRED_EVENT, expiredListener);
  });

  it.each([
    ["5xx", () => httpError(503)],
    ["network error", () => new AxiosError("Network Error", AxiosError.ERR_NETWORK)],
    ["timeout", () => new AxiosError("timeout of 30000ms exceeded", AxiosError.ECONNABORTED)],
  ])("keeps tokens when refresh fails with %s", async (_label, makeError) => {
    vi.spyOn(axios, "post").mockRejectedValue(makeError());

    await expect(apiClient.get("/me")).rejects.toMatchObject({ status: 401 });

    expect(localStorage.getItem(AUTH_TOKEN_KEY)).toBe(accessToken);
    expect(localStorage.getItem(AUTH_REFRESH_KEY)).toBe(refreshToken);
    expect(clearListener).not.toHaveBeenCalled();
  });

  it("retries the original request with the refreshed access token", async () => {
    const newAccess = mockJwt(3600);
    const newRefresh = mockJwt(9000);
    vi.spyOn(axios, "post").mockResolvedValue({
      data: { success: true, data: { accessToken: newAccess, refreshToken: newRefresh } },
    });
    let calls = 0;
    apiClient.defaults.adapter = async (config) => {
      calls += 1;
      if (calls === 1) throw httpError(401, config);
      return { data: { ok: true, auth: config.headers.Authorization }, status: 200, statusText: "", headers: {}, config };
    };

    const res = await apiClient.get("/me");

    expect(res.data).toEqual({ ok: true, auth: `Bearer ${newAccess}` });
    expect(localStorage.getItem(AUTH_REFRESH_KEY)).toBe(newRefresh);
    expect(clearListener).not.toHaveBeenCalled();
  });

  it("retries after 403 when the access token was already dropped (Spring anonymous → Access Denied)", async () => {
    const newAccess = mockJwt(3600);
    const newRefresh = mockJwt(9000);
    localStorage.removeItem(AUTH_TOKEN_KEY);
    vi.spyOn(axios, "post").mockResolvedValue({
      data: { success: true, data: { accessToken: newAccess, refreshToken: newRefresh } },
    });
    let calls = 0;
    apiClient.defaults.adapter = async (config) => {
      calls += 1;
      if (calls === 1) throw httpError(403, config);
      return { data: { ok: true, auth: config.headers.Authorization }, status: 200, statusText: "", headers: {}, config };
    };

    const res = await apiClient.get("/admin/try-on-monitoring");

    expect(res.data).toEqual({ ok: true, auth: `Bearer ${newAccess}` });
    expect(localStorage.getItem(AUTH_TOKEN_KEY)).toBe(newAccess);
    expect(clearListener).not.toHaveBeenCalled();
  });

  it("does not refresh on 403 while a valid access token is still present", async () => {
    const refreshSpy = vi.spyOn(axios, "post");
    apiClient.defaults.adapter = async (config) => {
      throw httpError(403, config);
    };

    await expect(apiClient.get("/admin/try-on-monitoring")).rejects.toMatchObject({ status: 403 });

    expect(refreshSpy).not.toHaveBeenCalled();
    expect(localStorage.getItem(AUTH_TOKEN_KEY)).toBe(accessToken);
    expect(clearListener).not.toHaveBeenCalled();
  });

  it("proactively renews an expired access token before sending the request", async () => {
    const newAccess = mockJwt(3600);
    const newRefresh = mockJwt(9000);
    localStorage.setItem(AUTH_TOKEN_KEY, mockJwt(-60));
    vi.spyOn(axios, "post").mockResolvedValue({
      data: { success: true, data: { accessToken: newAccess, refreshToken: newRefresh } },
    });
    apiClient.defaults.adapter = async (config) => ({
      data: { ok: true, auth: config.headers.Authorization },
      status: 200,
      statusText: "",
      headers: {},
      config,
    });

    const res = await apiClient.get("/admin/dashboard");

    expect(res.data).toEqual({ ok: true, auth: `Bearer ${newAccess}` });
    expect(localStorage.getItem(AUTH_TOKEN_KEY)).toBe(newAccess);
  });
});
