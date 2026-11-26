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

  // Browser SDK only — @sentry/nextjs pulls Node APIs into the Edge middleware graph.
  void import("@sentry/react").then(({ init }) => {
    init({
      dsn,
      environment: environment || undefined,
      tracesSampleRate: 0.1,
    });
  });
}