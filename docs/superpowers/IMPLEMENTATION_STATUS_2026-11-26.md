# Implementation status — 2026-11-26 (ops update)

## Code-DoD

Đã push `main` (`c612c98`…`dca485a`). Full CI xanh trên `dca485a` (E2E 131 passed). Rate-limit bump cho shared-IP runner.

## Ops đã làm (2026-11-26)

| Hạng mục | Kết quả |
|----------|---------|
| Oracle VM | **Running** — public IP **`213.35.112.238`** |
| API health | **UP** — `https://213-35-112-238.sslip.io/actuator/health` |
| Containers | backend / ai-vton / postgres / caddy **healthy** |
| Flyway prod | **V47** (deploy `851ceab`) |
| `.env.oracle` | `FITME_API_DOMAIN=213-35-112-238.sslip.io` |
| Vercel FE→API | `BACKEND_INTERNAL_URL` trỏ Oracle; FE Sentry Production Ready `110241c`+`dca485a` (DSN in bundle, `__SENTRY__` runtime) |
| Backup drill | **DONE** — `Drill đã chạy: 2026-11-26` |
| Perf smoke | p95 products **~557ms** (PASS) |
| UptimeRobot | FE `fitme-ai-mvp.vercel.app` **Up** + API `…/actuator/health` **Up** (monitor id `804819552`) |
| PayOS webhook | **DONE** — kênh `fitme-payment` (12928) → `https://213-35-112-238.sslip.io/api/v1/webhooks/payos` |
| Sentry | Org **FitMe** (US): BE + VTON smoke sent; FE Production `110241c`/`dca485a` (`@sentry/react`/`@sentry/node`, DSN baked) |
| FE analytics wiring | **Code DONE** — `AnalyticsScripts` + `gtag.ts` đọc `NEXT_PUBLIC_GA_ID` / `NEXT_PUBLIC_CLARITY_ID` |
| GA4 / Clarity (A0) | **DONE** 2026-11-26 — GA account+property FitMe + web stream; Clarity project FitMe; Vercel Production env set; redeploy via push |

## A0 chi tiết (DONE)

- GA4 Measurement ID: `G-BLG4C9HNW6` (property FitMe / stream FitMe Web → `fitme-ai-mvp.vercel.app`)
- Clarity Project ID: `zjry0umcgk`
- Vercel Production: `NEXT_PUBLIC_GA_ID` + `NEXT_PUBLIC_CLARITY_ID` (Config) set 2026-11-26
- Prod re-verify 2026-11-26: Ready `fitme-ai-bqkh315sv` (`dpl_9eYYvJw5pAv7Ng8VmMoHRijtVg5r`) — `gtag` + `window.clarity` + both IDs in runtime DOM

## Còn lại

1. Tag **`v1.0-rc`** — **DONE** (annotated, pushed @ `15ecab7`; re-verified on Ready `fitme-ai-bqkh315sv`).
2. Tag **`v1.0.0`** — **chưa**: cần handover local ≤30p + METRICS §7b còn CHƯA/STARTED (uptime 7d, reconcile, …).

Secret checklist + HANDOVER + METRICS cập nhật 2026-11-26 (A0 DONE).
