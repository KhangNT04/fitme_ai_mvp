"use client";

import axios from "axios";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { ApiWakeScreen } from "@/components/common/ApiWakeScreen";
import {
  API_BOOTSTRAP_RECOVERED_EVENT,
  API_BOOTSTRAP_TRANSIENT_EVENT,
  emitBootstrapRecovered,
} from "@/lib/api-bootstrap-events";
import { isTransientBootstrapError } from "@/lib/api-transient-error";
import { API_URL } from "@/utils/constants";

const PROBE_PATH = "/pricing/visibility";
const INITIAL_DELAY_MS = 2_000;
const MAX_DELAY_MS = 12_000;

function probeDelay(attempt: number): number {
  return Math.min(INITIAL_DELAY_MS + (attempt - 1) * 2_500, MAX_DELAY_MS);
}

async function probeApi(): Promise<void> {
  await axios.get(`${API_URL}${PROBE_PATH}`, {
    timeout: 12_000,
    headers: { Accept: "application/json" },
  });
}

export function ApiWakeProvider({ children }: { children: ReactNode }) {
  const [waking, setWaking] = useState(false);
  const [attempt, setAttempt] = useState(1);
  const aliveRef = useRef(true);
  const recoveredRef = useRef(false);

  const markRecovered = useCallback(() => {
    if (recoveredRef.current) return;
    recoveredRef.current = true;
    setWaking(false);
    emitBootstrapRecovered();
  }, []);

  const runProbeLoop = useCallback(async (startAttempt: number) => {
    let current = startAttempt;
    while (aliveRef.current && !recoveredRef.current) {
      setAttempt(current);
      try {
        await probeApi();
        markRecovered();
        return;
      } catch (error) {
        if (!isTransientBootstrapError(error)) {
          markRecovered();
          return;
        }
        setWaking(true);
        await new Promise((resolve) => setTimeout(resolve, probeDelay(current)));
        current += 1;
      }
    }
  }, [markRecovered]);

  useEffect(() => {
    aliveRef.current = true;
    recoveredRef.current = false;
    void runProbeLoop(1);
    return () => {
      aliveRef.current = false;
    };
  }, [runProbeLoop]);

  useEffect(() => {
    const onTransient = () => {
      if (!recoveredRef.current) {
        setWaking(true);
      }
    };
    const onRecovered = () => {
      recoveredRef.current = true;
      setWaking(false);
    };
    window.addEventListener(API_BOOTSTRAP_TRANSIENT_EVENT, onTransient);
    window.addEventListener(API_BOOTSTRAP_RECOVERED_EVENT, onRecovered);
    return () => {
      window.removeEventListener(API_BOOTSTRAP_TRANSIENT_EVENT, onTransient);
      window.removeEventListener(API_BOOTSTRAP_RECOVERED_EVENT, onRecovered);
    };
  }, []);

  return (
    <>
      {waking ? <ApiWakeScreen attempt={attempt} /> : null}
      {children}
    </>
  );
}