# Implementation status — 2026-11-26 (ops update)

## Code-DoD

Đã push `main` (`c612c98`…`851ceab`). Full `mvn test` xanh sau fix rate-limit.

## Ops đã làm (2026-11-26)

| Hạng mục | Kết quả |
|----------|---------|
| Oracle VM | **Running** — public IP **`213.35.112.238`** |
| API health | **UP** — `https://213-35-112-238.sslip.io/actuator/health` |
| Containers | backend / ai-vton / postgres / caddy **healthy** |
| Flyway prod | **V47** (deploy `851ceab`) |
| `.env.oracle` | `FITME_API_DOMAIN=213-35-112-238.sslip.io` |
| Vercel FE→API | `BACKEND_INTERNAL_URL` trỏ Oracle; FE Sentry Production Ready `110241c` (DSN in bundle, `__SENTRY__` runtime) |
| Backup drill | **DONE** — `Drill đã chạy: 2026-11-26` |
| Perf smoke | p95 products **~557ms** (PASS) |
| UptimeRobot | FE `fitme-ai-mvp.vercel.app` **Up** + API `…/actuator/health` **Up** (monitor id `804819552`) |
| PayOS webhook | **DONE** — kênh `fitme-payment` (12928) → `https://213-35-112-238.sslip.io/api/v1/webhooks/payos` |
| Sentry | Org **FitMe** (US): BE + VTON smoke sent; FE Production `110241c` (`@sentry/react`/`@sentry/node`, DSN baked) |

## Còn lại (blocker thủ công)

1. **GA / Clarity** — tạo property → `NEXT_PUBLIC_GA_ID` / `NEXT_PUBLIC_CLARITY_ID` trên Vercel.  
2. Tag **`v1.0-rc`** — cần A0 DONE (GA/Clarity); Ops P0 Sentry/Uptime/PayOS/secrets **DONE**. **`v1.0.0`** sau handover ≤30p + sổ đo §7b.  

Secret checklist + HANDOVER + METRICS đã cập nhật 2026-11-26.
