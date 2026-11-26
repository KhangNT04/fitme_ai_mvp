"use client";

import { Loader2, Sparkles } from "lucide-react";

interface ApiWakeScreenProps {
  attempt: number;
}

/** Full-screen overlay while the API host is waking (Render cold start, failover, …). */
export function ApiWakeScreen({ attempt }: ApiWakeScreenProps) {
  return (
    <div
      className="fixed inset-0 z-[200] flex flex-col items-center justify-center bg-background/95 px-6 text-center backdrop-blur-sm"
      role="status"
      aria-live="polite"
      aria-busy="true"
    >
      <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-violet-600 to-fuchsia-500 text-white shadow-lg shadow-violet-500/25">
        <Sparkles className="h-7 w-7" aria-hidden />
      </div>
      <Loader2 className="h-10 w-10 animate-spin text-violet-600" aria-hidden />
      <h1 className="font-display mt-6 text-xl font-semibold text-foreground sm:text-2xl">
        FitMe đang khởi động
      </h1>
      <p className="mt-3 max-w-md text-sm leading-relaxed text-muted-foreground sm:text-base">
        Máy chủ đang bật lại sau thời gian nghỉ. Bạn không cần làm gì — chúng tôi sẽ tự thử lại trong giây lát.
      </p>
      {attempt > 1 && (
        <p className="mt-4 text-xs text-muted-foreground">Lần thử {attempt}…</p>
      )}
    </div>
  );
}