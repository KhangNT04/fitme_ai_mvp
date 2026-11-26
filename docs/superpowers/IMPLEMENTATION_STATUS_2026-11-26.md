# Implementation status — 2026-11-26

Đặc tả 1.1 **đã duyệt**. Tiến độ theo Code-DoD / Ops-DoD.

## Code-DoD (repo)

| ID | Hạng mục | Trạng thái |
|---|---|---|
| A0 | Smoke tuần 4 | **PARTIAL** — BE/pricing OK; GA4/Clarity env thiếu trên Vercel |
| A1–A3 | Sentry FE/BE/VTON | **Code xong** — cần DSN prod (Ops) |
| A4 | VTON health indicator | **Code xong** |
| A5 | pytest CI | **Code xong** (53 pytest local pass) |
| A6 | VTON_MAX_JOBS | **Code xong** |
| A7 | IP rate limit | **Code xong** (unit test pass) |
| A8–A9 | Backup + secret docs | **Docs xong** — drill/tick Ops |
| B1 | PayOS reconcile | **Code xong** (unit test pass; IT cần Docker) |
| B2 | Alert PENDING >30p | **Code xong** |
| B3 | Expire tests | Có trong suite billing |
| B4 | V46 indexes | **Migration xong** — apply prod sau backup |
| B5 | Winback + unsubscribe | **Code xong** (flag default off) |
| B6 | ApiWake UI | **Code xong** |
| C1 | Top5 | **#1–#5 DONE** (confirm 2026-11-26) |
| C2 | Brand handover doc | **Xong** |
| C3 | brand-import CSV/JSON | **Xong** scripts/ |
| C4 | PWA manifest+SW | **Xong** tối thiểu |
| D | HANDOVER + RELEASE_NOTES draft | **Draft xong** |
| Tag rc / v1.0.0 | | **Chưa** — chờ Ops-DoD (DSN, Uptime, drill, GA, deploy) |

## Ops-DoD (cần bạn / SSH)

1. Bật Docker Desktop → chạy full `mvn test` / CI xanh local  
2. Set `NEXT_PUBLIC_GA_ID` + `NEXT_PUBLIC_CLARITY_ID` trên Vercel → verify A0  
3. Tạo Sentry projects → `SENTRY_DSN` / `NEXT_PUBLIC_SENTRY_DSN` / `VTON_SENTRY_DSN`  
4. UptimeRobot: FE + `/actuator/health`  
5. SSH Oracle: backup drill → ghi ngày vào `BACKUP_RESTORE_ORACLE_POSTGRES.md`  
6. Tick `SECRET_ROTATION_CHECKLIST.md`  
7. Deploy Oracle (`deploy-oracle.sh`) + Vercel sau merge  
8. ~~Confirm Top5~~ — đã làm trong repo  

## Verify đã chạy local (không Docker)

- `pytest` VTON: **53 passed**  
- `IpRateLimiterTest` + `BillingReconcileServiceTest` + stylist unit: **pass**  
- Vitest `api-transient-error` + `api-client`: **19 passed**  
- Integration tests: **blocked** — Docker Desktop không chạy  

## Git

Chưa commit (theo rule: chỉ commit khi bạn yêu cầu). Nói “commit hết” nếu muốn gom PR/commit.
