"use client";

import { useEffect } from "react";
import { initSentryClient } from "@/lib/sentry-client";

export function SentryClientInit() {
  useEffect(() => {
    initSentryClient();
  }, []);
  return null;
}