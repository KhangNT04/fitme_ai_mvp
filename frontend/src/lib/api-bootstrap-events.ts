export const API_BOOTSTRAP_TRANSIENT_EVENT = "fitme:api-bootstrap-transient";
export const API_BOOTSTRAP_RECOVERED_EVENT = "fitme:api-bootstrap-recovered";

export function emitBootstrapTransient(): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new Event(API_BOOTSTRAP_TRANSIENT_EVENT));
}

export function emitBootstrapRecovered(): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new Event(API_BOOTSTRAP_RECOVERED_EVENT));
}