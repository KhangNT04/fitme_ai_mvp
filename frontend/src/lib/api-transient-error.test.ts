import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";
import { describe, expect, it } from "vitest";
import { isTransientBootstrapError } from "./api-transient-error";

function axiosError(status: number | undefined, code?: string, message = "err") {
  return new AxiosError(message, code, { headers: new axios.AxiosHeaders() } as InternalAxiosRequestConfig, null, status
    ? { status, statusText: "", headers: {}, config: { headers: new axios.AxiosHeaders() } as InternalAxiosRequestConfig, data: {} }
    : undefined);
}

describe("isTransientBootstrapError", () => {
  it.each([502, 503, 504])("detects HTTP %i", (status) => {
    expect(isTransientBootstrapError(axiosError(status))).toBe(true);
  });

  it("ignores 401", () => {
    expect(isTransientBootstrapError(axiosError(401))).toBe(false);
  });

  it("detects network and timeout", () => {
    expect(isTransientBootstrapError(axiosError(undefined, AxiosError.ERR_NETWORK))).toBe(true);
    expect(isTransientBootstrapError(axiosError(undefined, AxiosError.ECONNABORTED, "timeout of 30000ms exceeded"))).toBe(
      true,
    );
  });
});