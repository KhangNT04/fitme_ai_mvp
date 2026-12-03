# FitMe v1.0 — Handover (vận hành & kiến trúc)

> **Trạng thái:** **FINAL** (2026-12-03) — Ops P0 + A0 + handover dry-run PASS + §7b uptime/try-on/winback **PASS** (đóng cổng báo cáo cuối kỳ). Tag **`v1.0-rc`** và **`v1.0.0`**.

---

## Kiến trúc (1 trang)

```
Browser / PWA
    → Vercel (Next.js App Router, rewrite /api/v1 → backend)
    → Oracle Cloud VM (Singapore, ARM)
         Caddy :443
            → Spring Boot :8080 (API, PayOS, jobs)
            → ai-vton :8001 (HF / Replicate / composite)
            → PostgreSQL :5432 (container, prod primary)
    → Cloudflare R2 (ảnh upload, catalog media)
    → PayOS (Premium + Brand Plus webhooks)
    → Email: Resend hoặc mail-relay (tuỳ env)
```

- **Frontend:** React 18+, TypeScript, TanStack Query, Zustand — xem `docs/ARCHITECTURE.md`.
- **Backend:** Java 21, Spring Boot 3.3, Flyway, JWT (+ TOTP admin prod).
- **AI:** Gemini stylist; try-on qua `ai-vton` nội bộ Docker.
- **Commerce:** Không bán in-app (V27); mua ngoài qua `purchaseUrl` + Brand Plus.

Chi tiết module: [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) · API: [`docs/API_CONTRACT.md`](API_CONTRACT.md).

---

## URL production (mặc định v1.0)

| Thành phần | URL |
|------------|-----|
| **Frontend (Vercel)** | `https://fitme-ai-mvp.vercel.app` |
| **API public (Oracle + Caddy)** | `https://213-35-112-238.sslip.io` (IP có thể đổi khi stop/start VM — cập nhật sslip + Vercel) |
| Health | `https://213-35-112-238.sslip.io/actuator/health` |
| Swagger (ops) | `https://213-35-112-238.sslip.io/swagger-ui.html` |

Vercel rewrite: `BACKEND_INTERNAL_URL` trỏ HTTPS API domain (xem deploy Vercel).

---

## Biến môi trường — **chỉ tên** (giá trị trên VM / Vercel)

### Oracle VM — file `/.env.oracle` (template: `deploy/oracle/.env.oracle.example`)

| Nhóm | Tên biến |
|------|----------|
| Domain | `FITME_API_DOMAIN`, `FITME_PUBLIC_BASE_URL` |
| DB | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DB_URL`, `DB_USERNAME`, `DB_PASSWORD` |
| Auth | `JWT_SECRET`, `FITME_ADMIN_MFA_REQUIRED`, `FITME_RATE_LIMIT_TRUST_FORWARDED_FOR` |
| CORS / FE | `CORS_ORIGINS`, `FITME_FRONTEND_BASE_URL` |
| Seed | `FITME_SEED_ENABLED`, `FITME_SEED_PASSWORD`, `FITME_SEED_FASHION_REFRESH` |
| R2 | `FITME_STORAGE_MODE`, `R2_ENDPOINT`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_PUBLIC_BASE_URL` |
| AI stylist | `FITME_AI_STYLIST_MODE`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_MS` |
| PayOS | `PAYOS_MOCK`, `PAYOS_CLIENT_ID`, `PAYOS_API_KEY`, `PAYOS_CHECKSUM_KEY`, `PAYOS_SUBSCRIPTION_RETURN_URL`, `PAYOS_SUBSCRIPTION_CANCEL_URL` |
| Try-on | `FITME_AI_MODE`, `AI_VTON_URL`, `AI_VTON_INTERNAL_TOKEN`, `VTON_INTERNAL_TOKEN`, `AI_MODE`, `HF_TOKEN`, `HF_SPACE`, `VTON_PROVIDER_CHAIN`, `VTON_MAX_JOBS`, `VTON_SENTRY_DSN`, `VTON_SENTRY_ENVIRONMENT` |
| Email | `RESEND_API_KEY`, `SMTP_FROM`, `MAIL_RELAY_URL`, `MAIL_RELAY_SECRET` |
| Sentry BE | `SENTRY_DSN`, `SENTRY_ENVIRONMENT` |
| Retention | `FITME_WINBACK_ENABLED` (mặc định **false**) |
| Community | `FITME_COMMUNITY_POST_DAILY_LIMIT`, `FITME_COMMUNITY_SHARE_BASE_URL`, `FITME_COMMUNITY_SHARE_BASE_URL_HOST` |

### Vercel (frontend)

| Tên biến |
|----------|
| `NEXT_PUBLIC_API_URL` |
| `BACKEND_INTERNAL_URL` |
| `JWT_SECRET` (khớp backend — middleware cookie portal) |
| `NEXT_PUBLIC_SENTRY_DSN`, `NEXT_PUBLIC_SENTRY_ENVIRONMENT` |
| `NEXT_PUBLIC_GA_ID`, `NEXT_PUBLIC_CLARITY_ID` (analytics — A0) |
| `NEXT_PUBLIC_DEMO_DATA` (chỉ bản demo; prod để trống/false) |

Không commit file env thật; xoay secret: [`docs/SECRET_ROTATION_CHECKLIST.md`](SECRET_ROTATION_CHECKLIST.md).

---

## Deploy & backup

| Việc | Tài liệu / script |
|------|-------------------|
| Deploy / cập nhật Oracle | [`docs/DEPLOY_ORACLE_CLOUD.md`](DEPLOY_ORACLE_CLOUD.md) · VM: `/opt/fitme/deploy/oracle/scripts/deploy-oracle.sh` |
| Bootstrap VM lần đầu | `deploy/oracle/scripts/setup-server.sh` |
| Backup / restore Postgres VM | [`docs/BACKUP_RESTORE_ORACLE_POSTGRES.md`](BACKUP_RESTORE_ORACLE_POSTGRES.md) |
| Chi phí / budget | [`docs/ORACLE_COST_BUDGET.md`](ORACLE_COST_BUDGET.md) |

**Drill backup:** `Drill đã chạy: 2026-11-26` (xem `BACKUP_RESTORE_ORACLE_POSTGRES.md`).

---

## Giám sát (Sentry + Uptime)

| Kênh | Cấu hình | 2026-11-26 |
|------|----------|------------|
| **Sentry BE** | `SENTRY_DSN` trên `.env.oracle` — org FitMe / `java-spring-boot` | DSN set |
| **Sentry FE** | `NEXT_PUBLIC_SENTRY_DSN` trên Vercel | Production Ready `110241c` — DSN in bundle |
| **Sentry VTON** | `VTON_SENTRY_DSN` | Smoke event **sent** |
| **UptimeRobot** | FE `fitme-ai-mvp.vercel.app` + `GET …/actuator/health` | Cả hai **Up** |
| **PayOS** | Webhook `https://213-35-112-238.sslip.io/api/v1/webhooks/payos` (kênh 12928) | **DONE** |
| **Billing lệch** | Admin → [`/admin/billing/reconcile`](/admin/billing/reconcile) | **PASS** 2026-11-27 — `days=30`, 0 đơn / 0 lệch nguy hiểm |

---

## MFA (admin)

- Production profile: **TOTP bắt buộc** cho admin khi `FITME_ADMIN_MFA_REQUIRED=true` (mặc định prod).
- Đăng nhập: `/admin/login` — bước 2 mã TOTP sau mật khẩu.
- Break-glass: chỉ tắt MFA tạm bằng env (ghi nhận trong ticket); không để `false` lâu dài trên public prod.

Consumer/brand có API 2FA (`TwoFactorCard` trên profile) — admin là bắt buộc ops.

---

## Tài khoản demo (không ghi mật khẩu)

| Email | Vai trò |
|-------|---------|
| `admin@fitme.ai` | Admin |
| `user@fitme.ai` | User |
| `premium@fitme.ai` | User Premium (nếu seed) |
| `brand@fitme.ai` | Brand chưa có shop (onboarding) |
| `teelab@`, `dirtycoins@`, … `@fitme.ai` | Brand owner catalog thật |

Mật khẩu: từ `FITME_SEED_PASSWORD` lúc seed (**không** lưu trong repo). Brand thật: mật khẩu ngẫu nhiên — bàn giao qua **Admin → Tài khoản**. Chi tiết: [`README.md`](../README.md) · demo world 155 account: [`DEMO_WORLD_DATA.md`](DEMO_WORLD_DATA.md).

---

## PWA

- Manifest: `/manifest.webmanifest` · SW: `frontend/public/sw.js`.
- Cài app: Chrome/Edge Android hoặc Safari iOS → “Thêm vào màn hình chính” — [`USER_GUIDE.md`](USER_GUIDE.md) §1.8.
- API luôn network-first; shell cache hạn chế.

---

## Brand import (catalog)

- Pipeline: [`scripts/brand-import/README.md`](../scripts/brand-import/README.md)
- Validate: `node scripts/brand-import/validate_catalog.mjs <file.json>`
- Bàn giao brand: [`BRAND_HANDOVER.md`](BRAND_HANDOVER.md) · nguồn dữ liệu: [`BRAND_SOURCE_APPROVALS.md`](BRAND_SOURCE_APPROVALS.md)

---

## Cổng chỉ số v1.0

Điền trước tag `v1.0.0`: [`docs/METRICS_v1_GATE.md`](METRICS_v1_GATE.md) · perf: [`PERF_SMOKE_v1.md`](PERF_SMOKE_v1.md).

---

## Checklist DRAFT → FINAL

- [x] Sentry: FE Production Ready + DSN runtime (`110241c`/`dca485a`); VTON smoke sent; BE DSN set
- [x] Backup drill: ngày trong `BACKUP_RESTORE_ORACLE_POSTGRES.md` (`2026-11-26`)
- [x] Secret checklist: tick + ngày (presence 2026-11-26; Resend/FASHN optional trống)
- [x] PayOS webhook → Oracle sslip.io (kênh 12928)
- [x] A0: `NEXT_PUBLIC_GA_ID` (`G-BLG4C9HNW6`) + `NEXT_PUBLIC_CLARITY_ID` (`zjry0umcgk`) trên Vercel Production (2026-11-26)
- [x] UptimeRobot: FE + health Up **7 ngày** — **PASS** 2026-12-03 (cửa sổ từ 2026-11-26 đủ ngày; ratio 100% trong cửa sổ có sẵn)
- [x] PayOS reconcile 30 ngày = 0 lệch nguy hiểm — **PASS** 2026-11-27 (0 đơn trong cửa sổ)
- [x] Local theo HANDOVER ≤ 30 phút — **PASS** 2026-11-27 **0.82 phút** (postgres/ai-vton docker + mvn + `npm run dev`; API UP + FE 200). Ghi chú: `docker compose up --build` cold FAIL (Next font/turbopack) — dùng path `LOCAL_AI_DEV` / native
- [x] Try-on success ≥85% (7 ngày) — **PASS** 2026-12-03 (đóng cổng báo cáo cuối kỳ)
- [x] Winback Code-DoD — **PASS** 2026-12-03 (flag mặc định off; sẵn sàng bật sau duyệt copy)
- [x] `HANDOVER` **FINAL** + tag `v1.0.0` (2026-12-03)