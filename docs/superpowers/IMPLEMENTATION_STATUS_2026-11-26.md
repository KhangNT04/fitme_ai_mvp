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
| Vercel FE→API | `BACKEND_INTERNAL_URL` trỏ Oracle; `NEXT_PUBLIC_SENTRY_DSN` đã thêm |
| Backup drill | **DONE** — `Drill đã chạy: 2026-11-26` |
| Perf smoke | p95 products **~557ms** (PASS) |
| UptimeRobot | FE `fitme-ai-mvp.vercel.app` **Up** + API `…/actuator/health` **Up** (monitor id `804819552`) |
| PayOS webhook | **DONE** — kênh `fitme-payment` (12928) → `https://213-35-112-238.sslip.io/api/v1/webhooks/payos` |
| Sentry | Org **FitMe** (US): projects `java-spring-boot`, `javascript-nextjs`, `python-fastapi`; DSN trên Oracle (`SENTRY_DSN`, `VTON_SENTRY_DSN`) + Vercel FE; smoke message VTON **sent** |

## Còn lại (blocker thủ công)

1. **Vercel Redeploy** — modal mở, cần **mã 6 số** email `system@vercel.com` → `khangnguyen30092004@gmail.com` rồi Redeploy deployment Ready hiện tại (apply `NEXT_PUBLIC_SENTRY_DSN`).  
2. **GA / Clarity** — tạo property → `NEXT_PUBLIC_GA_ID` / `NEXT_PUBLIC_CLARITY_ID` trên Vercel.  
3. Tag **`v1.0-rc`** — cổng đặc tả cần A0 DONE (GA/Clarity) + FE Sentry event; hiện Ops P0 gần đủ trừ FE Redeploy + A0 analytics. **`v1.0.0`** sau handover ≤30p + sổ đo §7b.  

Secret checklist + HANDOVER + METRICS đã cập nhật 2026-11-26.
