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
| FE analytics wiring | **Code DONE** — `AnalyticsScripts` + `gtag.ts` đọc `NEXT_PUBLIC_GA_ID` / `NEXT_PUBLIC_CLARITY_ID` (no-op khi trống) |

## Còn lại (blocker thủ công)

1. **GA / Clarity (A0)** — **BLOCKED** (2026-11-26 tối):
   - Vercel Production **không** có `NEXT_PUBLIC_GA_ID` / `NEXT_PUBLIC_CLARITY_ID` (đã search env UI).
   - HTML prod **không** load gtag/Clarity (đúng khi thiếu ID).
   - Tạo property cần đăng nhập: Google Analytics → Google account sign-in; Clarity → Microsoft/Google/Facebook sign-in.
   - Gmail/Google session trong browser **chưa** đăng nhập (challenge password / identifier). Không có ID sẵn trong repo → **không** invent fake IDs.
   - **Unblock:** người có quyền đăng nhập GA4 + Clarity → tạo property cho `fitme-ai-mvp.vercel.app` → dán Measurement ID / Project ID vào Vercel Production → Redeploy → verify Realtime hit → tick METRICS A0.

2. Tag **`v1.0-rc`** — **chưa tạo**. Spec: cần Ops P0 (Sentry/Uptime/PayOS/secrets/drill) **DONE** **và** A0 (GA/Clarity hit) **DONE**. A0 còn BLOCKED → không tag. **`v1.0.0`** sau handover ≤30p + sổ đo §7b — cũng chưa.

Secret checklist + HANDOVER + METRICS cập nhật 2026-11-26 (blocker A0 ghi rõ).
