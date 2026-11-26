# Implementation status — 2026-11-26 (cập nhật)

Đặc tả 1.1 **đã duyệt**. Tiến độ theo Code-DoD / Ops-DoD.

## Code-DoD (repo)

| ID | Hạng mục | Trạng thái |
|---|---|---|
| A0 | Smoke tuần 4 | **PARTIAL** — FE sống; GA/Clarity ID chưa trên Vercel (false-positive CSS `g-background`); **Oracle API DOWN** (`140-238-1-2.sslip.io` không kết nối được 2026-11-26) |
| A1–A3 | Sentry FE/BE/VTON | **Code xong** — cần DSN prod (Ops) |
| A4 | VTON health indicator | **Code xong** |
| A5 | pytest CI | **Code xong** (53 pytest pass) |
| A6 | VTON_MAX_JOBS | **Code xong** |
| A7 | IP rate limit | **Code xong** + reset limiter giữa IT (tránh 429 nhiễm suite) |
| A8–A9 | Backup + secret docs | **Docs xong** — drill/tick Ops |
| B1–B6 | Billing / winback / ApiWake / V46 | **Code xong** |
| C1 | Top5 | **#1–#5 DONE** |
| C2–C4 | Brand handover / import / PWA+TWA notes | **Xong** (+ CSV→JSON) |
| D | HANDOVER + RELEASE_NOTES | **Draft** — chờ Ops đo METRICS |
| Tag rc / v1.0.0 | | **Chưa** — Ops-DoD + Oracle UP |

## Verify local (2026-11-26)

| Suite | Kết quả |
|-------|---------|
| VTON pytest | **53 passed** |
| Frontend vitest | **487 passed** (91 files) |
| Frontend `npm run build` | **OK** |
| Brand import validate + CSV→JSON | **OK** (~0.2s validate) |
| Backend IT (Docker fallback PG) | Rate-limit pollution **đã sửa**; re-run subset đang xanh hơn (xem commit follow-up). Full suite nên chạy lại sau fix |

## Ops-DoD (cần bạn / SSH) — blocker tag

1. **Oracle VM / API down** — kiểm tra instance + `docker compose ps` + Caddy  
2. Docker Desktop bật (đã start được trên máy agent) → full `mvn test`  
3. Vercel: `NEXT_PUBLIC_GA_ID`, `NEXT_PUBLIC_CLARITY_ID`  
4. Sentry DSN ×3  
5. UptimeRobot FE + `/actuator/health`  
6. Backup drill → ghi ngày vào `BACKUP_RESTORE_ORACLE_POSTGRES.md`  
7. Tick `SECRET_ROTATION_CHECKLIST.md`  
8. Deploy Oracle + Vercel sau push  
9. Tag `v1.0-rc` rồi `v1.0.0`

## Git

Commit Code-DoD: `c612c98`. Follow-up IT fix + CSV/TWA docs: commit tiếp theo (không push trừ khi bạn yêu cầu).
