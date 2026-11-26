# Implementation status — 2026-11-26 (ops update)

## Code-DoD

Đã commit local (`c612c98`, `05b10eb`) — **chưa push**. Full `mvn test` xanh sau fix rate-limit.

## Ops đã làm (2026-11-26)

| Hạng mục | Kết quả |
|----------|---------|
| Oracle VM | **Running** — public IP **`213.35.112.238`** (không còn `140.238.1.2`) |
| API health | **UP** — `https://213-35-112-238.sslip.io/actuator/health` |
| Containers | backend / ai-vton / postgres / caddy **healthy** |
| `.env.oracle` | `FITME_API_DOMAIN=213-35-112-238.sslip.io` đã đúng |
| Vercel FE→API | `/api/v1/pricing` + products **200** (BACKEND vừa cập nhật + redeploy) |
| Backup drill | **DONE** — dump `fitme-20261126-114443.dump` + restore side-DB `fitme_drill` (66 tables) |
| Perf smoke | p95 products **~557ms** (PASS) |
| UptimeRobot | Monitor FE `fitme-ai-mvp.vercel.app` **Up**; UI lỗi khi tạo monitor thứ 2 (API health) |
| PayOS webhook | **DONE** — kênh `fitme-payment` (id 12928, khớp keys Oracle) → `https://213-35-112-238.sslip.io/api/v1/webhooks/payos`. Kênh 12929 (keys khác, ngrok) **không** dùng prod |

## Còn lại (cần bạn / push)

1. **Push** 2 commit local → SSH deploy Oracle (Flyway prod đang **V45**; V46/V47 chưa apply)  
2. UptimeRobot: thêm `https://213-35-112-238.sslip.io/actuator/health` (UI “New” đang error — thử lại hoặc + New thủ công)  
3. Vercel: `NEXT_PUBLIC_GA_ID`, `NEXT_PUBLIC_CLARITY_ID`, `NEXT_PUBLIC_SENTRY_DSN` (chưa có)  
4. Sentry: tạo project + DSN ×3 (tab đang GitHub setup)  
5. Tag `v1.0-rc` / `v1.0.0` sau khi trên hoàn tất  
