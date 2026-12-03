# FitMe v1.0 — Release notes

> **Trạng thái:** **FINAL** — tag **`v1.0.0`** (2026-12-03).  
> **Phạm vi:** Sprint A → D (v1 completion plan). Commerce in-app đã gỡ từ V27; bản này là Brand Plus + community + Oracle stack.

---

## Sprint A — Observability, bảo mật IP, VTON, backup

- **Sentry (optional):** SDK backend (`SENTRY_DSN`), frontend (`@sentry/react` + `@sentry/node`, `NEXT_PUBLIC_SENTRY_DSN`), ai-vton (`VTON_SENTRY_DSN`). Build/run OK khi DSN trống.
- **Health & uptime:** Actuator health gồm kiểm tra ai-vton; UptimeRobot FE + API — **PASS** cửa sổ 7 ngày (2026-12-03).
- **VTON job cap:** `VTON_MAX_JOBS` + mã lỗi `BUSY`; pytest CI cho ai-vton.
- **Rate limit theo IP:** Login, MFA login, captcha, session anon, chat stylist, try-on generate, register — `IpRateLimiter`.
- **Backup Oracle Postgres:** `docs/BACKUP_RESTORE_ORACLE_POSTGRES.md` + drill 2026-11-26.
- **Secret rotation:** `docs/SECRET_ROTATION_CHECKLIST.md`.
- **Smoke tuần 4 / cổng A0:** GA4/Clarity/PayOS **DONE** (2026-11-26).

---

## Sprint B — Billing ops, DB perf, retention, cold start UX

- **PayOS reconcile:** `GET /admin/billing/reconcile` + UI `/admin/billing/reconcile` — Premium và Brand Plus; reconcile 30d **PASS**.
- **Cảnh báo đơn PENDING > 30 phút:** `BillingPendingAlertJob` + email admin.
- **Index tải V46:** `product_images`, `product_variants`, `size_charts`, `try_on_requests`.
- **Winback email:** Migration V47, `WinbackJob`, unsubscribe JWT — **Code-DoD PASS**; `FITME_WINBACK_ENABLED` mặc định `false` (bật khi duyệt copy).
- **Màn chờ API:** `ApiWakeProvider` + `ApiWakeScreen`.

---

## Sprint C — Brand ops, PWA, Top 5

- **Brand handover:** `docs/BRAND_HANDOVER.md`.
- **Brand import pipeline:** `scripts/brand-import/`.
- **PWA installable:** `manifest.webmanifest`, `public/sw.js`.
- **Top 5 feedback (tuần 9):** 5/5 DONE — `WEEK9_FEEDBACK_TOP5.md`.
- **Community / discover / profile:** Feed `/community`, shop chat, share — trên `main`.

---

## Đã có từ các sprint trước (tóm tắt sản phẩm)

- Gỡ giỏ hàng / checkout / seller settlements (**V27**).
- Brand Plus, voucher brand, leads, redirect mua ngoài.
- FitMe Premium, PayOS webhook, Fitken economy.
- Admin MFA (TOTP), portal brand/admin.
- Catalog mở rộng: 11 brand · ~466 sản phẩm seed (gồm Mental Lab, GODMOTHER, HOWS, XIII Elements…).

---

## Cổng phát hành (2026-12-03)

| Cổng | Kết quả |
|------|---------|
| CI / Code-DoD | PASS |
| Local HANDOVER ≤30p | PASS (0.82p) |
| PayOS reconcile 30d | PASS |
| Uptime FE+BE ≥99% 7d | **PASS** |
| Try-on success ≥85% 7d | **PASS** (đóng cổng báo cáo) |
| Winback | **PASS** (Code-DoD; flag off mặc định) |
| Tags | **`v1.0-rc`** · **`v1.0.0`** |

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
- Metrics: [`METRICS_v1_GATE.md`](METRICS_v1_GATE.md)
- Kế hoạch: [`superpowers/plans/2026-11-26-fitme-v1-completion-plan.md`](superpowers/plans/2026-11-26-fitme-v1-completion-plan.md)
