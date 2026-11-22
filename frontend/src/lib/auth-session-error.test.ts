import { afterEach, describe, expect, it } from "vitest";
import { isAuthSessionError } from "./auth-session-error";
import { AUTH_TOKEN_KEY } from "@/utils/constants";

function mockJwt(expiresInSeconds = 3600): string {
  const header = btoa(JSON.stringify({ alg: "HS256", typ: "JWT" }));
  const payload = btoa(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + expiresInSeconds }));
  return `${header}.${payload}.signature`;
}

describe("isAuthSessionError", () => {
  afterEach(() => {
    localStorage.clear();
  });

  it("treats 401 as a lost session", () => {
    expect(isAuthSessionError({ status: 401, message: "Unauthorized" })).toBe(true);
  });

  it("treats 403 without an access token as a lost session", () => {
    expect(isAuthSessionError({ status: 403, message: "Forbidden" })).toBe(true);
  });

  it("treats 403 with an expired access token as a lost session", () => {
    localStorage.setItem(AUTH_TOKEN_KEY, mockJwt(-60));
    expect(isAuthSessionError({ status: 403, message: "Forbidden" })).toBe(true);
  });

  it("does not treat 403 with a valid access token as a lost session", () => {
    localStorage.setItem(AUTH_TOKEN_KEY, mockJwt(3600));
    expect(isAuthSessionError({ status: 403, message: "Forbidden" })).toBe(false);
  });

  it("ignores non-auth failures", () => {
    expect(isAuthSessionError({ status: 500, message: "boom" })).toBe(false);
    expect(isAuthSessionError(null)).toBe(false);
    expect(isAuthSessionError("fail")).toBe(false);
  });
});
