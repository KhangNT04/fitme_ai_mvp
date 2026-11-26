import axios, { AxiosError } from "axios";

/** True for cold-start / proxy wake failures that merit an automatic retry. */
export function isTransientBootstrapError(error: unknown): boolean {
  if (!axios.isAxiosError(error)) {
    return false;
  }
  const status = error.response?.status;
  if (status === 502 || status === 503 || status === 504) {
    return true;
  }
  if (status !== undefined) {
    return false;
  }
  const code = error.code;
  return (
    code === AxiosError.ERR_NETWORK ||
    code === AxiosError.ECONNABORTED ||
    /timeout/i.test(error.message)
  );
}