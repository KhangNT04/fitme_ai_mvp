# FitMe v1.0 — Release notes (DRAFT)

> **Trạng thái:** DRAFT — cập nhật khi tag `v1.0-rc` / `v1.0.0`.  
> **Phạm vi:** Sprint A → C (v1 completion plan). Commerce in-app đã gỡ từ V27; bản này là Brand Plus + community + Oracle stack.

---

## Sprint A — Observability, bảo mật IP, VTON, backup

- **Sentry (optional):** SDK backend (`SENTRY_DSN`), frontend (`@sentry/react` + `@sentry/node`, `NEXT_PUBLIC_SENTRY_DSN`), ai-vton (`VTON_SENTRY_DSN`). Build/run OK khi DSN trống.
- **Health & uptime:** Actuator health gồm kiểm tra ai-vton; tài liệu UptimeRobot (`DEPLOY_ORACLE_CLOUD.md`).
- **VTON job cap:** `VTON_MAX_JOBS` + mã lỗi `BUSY`; pytest CI cho ai-vton (`test_job_limits.py`, workflow CI).
- **Rate limit theo IP:** Login, MFA login, captcha, session anon, chat stylist, try-on generate — `IpRateLimiter` + test integration (`IpRateLimitIntegrationTest`, P0 try-on/chat spam).
- **Backup Oracle Postgres:** `docs/BACKUP_RESTORE_ORACLE_POSTGRES.md` + quy trình pg_dump trên VM.
- **Secret rotation:** `docs/SECRET_ROTATION_CHECKLIST.md`.
- **Smoke tuần 4 / cổng A0:** Ma trận trong `docs/METRICS_v1_GATE.md` — GA4/Clarity/PayOS **DONE** (2026-11-26).

---

## Sprint B — Billing ops, DB perf, retention, cold start UX

- **PayOS reconcile:** `GET /admin/billing/reconcile` + UI `/admin/billing/reconcile` — Premium và Brand Plus; test `BillingReconcileIntegrationTest`.
- **Cảnh báo đơn PENDING > 30 phút:** `BillingPendingAlertJob` + email admin; test `BillingPendingAlertIntegrationTest`.
- **Test expire/renew:** Bổ sung coverage job hết hạn gói (Premium / Brand Plus).
- **Index tải V46:** `V46__load_indexes.sql` — `product_images`, `product_variants`, `size_charts`, `try_on_requests (user_id, created_at)`.
- **Winback email:** Migration V47, `WinbackJob`, unsubscribe JWT — **`FITME_WINBACK_ENABLED` / `fitme.winback.enabled` mặc định `false`** cho đến khi ops bật.
- **Màn chờ API (cold start / 502–504):** `ApiWakeProvider` + `ApiWakeScreen`; test `api-transient-error.test.ts`.

---

## Sprint C — Brand ops, PWA, Top 5 proposal

- **Brand handover 1 trang:** `docs/BRAND_HANDOVER.md`.
- **Brand import pipeline:** `scripts/brand-import/` (JSON template, `validate_catalog.mjs`, README checklist ≤30 phút target).
- **PWA installable:** `manifest.webmanifest`, service worker `public/sw.js`, đăng ký trong `layout.tsx`; hướng dẫn `USER_GUIDE` §1.8.
- **Top 5 feedback (tuần 9):** #1 brand pagination, #2 INF-14 accept v1.0, #3 PWA `/community`, #4 QA docs, #5 register IP limit — xem `WEEK9_FEEDBACK_TOP5.md`.
- **Community / discover / profile (trước C):** Feed `/community`, quick share từ discover, profile tabs — đã có trên `main` (ngoài sprint label nhưng là bề mặt v1).

---

## Đã có từ các sprint trước (tóm tắt sản phẩm)

- Gỡ giỏ hàng / checkout / seller settlements (**V27**).
- Brand Plus, voucher brand, leads, redirect mua ngoài.
- FitMe Premium, PayOS webhook, Fitken economy.
- Admin MFA (TOTP), portal brand/admin.

---

## Known gaps (không chặn nháp release notes)

- SEC-ABU-02: đã thêm register IP limit (10/15p); captcha phép cộng vẫn yếu; INF-14 nếu scale.
- INF-14: rate limit in-memory đơn instance.
- **A0 GA/Clarity DONE** (2026-11-26): `G-BLG4C9HNW6` + Clarity `zjry0umcgk` trên Vercel Production.
- METRICS (2026-11-27): handover ≤30p **PASS** (0.82p); PayOS reconcile 30d **PASS** (0 lệch); winback **N/A** (flag off). Còn **chặn `v1.0.0`**: uptime 7d (STARTED, đủ ≈ 2026-12-03) + try-on ≥85% (0 mẫu / INSUFFICIENT).
- Winback **off** by design (`FITME_WINBACK_ENABLED=false`).
- Tags: **`v1.0-rc` pushed**; **`v1.0.0` chưa** (chỉ cửa sổ lịch §7b — không provisional).

---

## Upgrade / deploy notes

1. Backup Postgres trước Flyway (`BACKUP_RESTORE_ORACLE_POSTGRES.md`).
2. `./deploy/oracle/scripts/deploy-oracle.sh` trên VM.
3. Vercel redeploy sau đổi `BACKEND_INTERNAL_URL` / Sentry / GA.
4. Xác nhận `PAYOS_MOCK=false` trên prod.
5. Không bật `FITME_WINBACK_ENABLED` cho đến khi copy email được duyệt.

---

## Liên kết

- Handover: [`HANDOVER_v1.0.md`](HANDOVER_v1.0.md)
- Kế hoạch: [`superpowers/plans/2026-11-26-fitme-v1-completion-plan.md`](superpowers/plans/2026-11-26-fitme-v1-completion-plan.md)