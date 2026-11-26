let clientInitialized = false;

/** Browser-only Sentry init; safe to call multiple times (first call wins). */
export function initSentryClient(): void {
  if (clientInitialized || typeof window === "undefined") {
    return;
  }

  const dsn = process.env.NEXT_PUBLIC_SENTRY_DSN?.trim();
  if (!dsn) {
    return;
  }

  clientInitialized = true;
  const environment = process.env.NEXT_PUBLIC_SENTRY_ENVIRONMENT?.trim();

  // Use @sentry/nextjs (declared dependency); @sentry/react is transitive only.
  void import("@sentry/nextjs").then(({ init }) => {
    init({
      dsn,
      environment: environment || undefined,
      sendDefaultPii: false,
      tracesSampleRate: 0.1,
    });
  });
}