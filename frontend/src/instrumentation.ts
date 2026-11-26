/**
 * Optional Sentry for the Next.js server runtime.
 * No-op when NEXT_PUBLIC_SENTRY_DSN is unset (local dev / CI without Sentry).
 */
export async function register() {
  // Never load Node Sentry into the Edge/middleware graph.
  if (process.env.NEXT_RUNTIME === "edge") {
    return;
  }

  const dsn = process.env.NEXT_PUBLIC_SENTRY_DSN?.trim();
  if (!dsn) {
    return;
  }

  const { init } = await import("@sentry/node");
  const environment = process.env.NEXT_PUBLIC_SENTRY_ENVIRONMENT?.trim();

  init({
    dsn,
    environment: environment || undefined,
    tracesSampleRate: 0.1,
  });
}