"use client";

import { useEffect } from "react";

/**
 * Registers the minimal shell service worker in production only.
 */
export function PwaServiceWorkerRegister() {
  useEffect(() => {
    if (process.env.NODE_ENV !== "production") return;
    if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;

    navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {
      /* non-fatal: PWA install may still work where SW unsupported */
    });
  }, []);

  return null;
}