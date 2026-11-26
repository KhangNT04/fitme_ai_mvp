# FitMe v1.0 — Sổ đo cổng phát hành

Điền trước `v1.0-rc` / `v1.0.0` theo đặc tả 1.1 §7b.

| Chỉ số | Kết quả | Ngày | Người | Ghi chú |
|---|---|---|---|---|
| **A0** GA4 hit trên prod | **BLOCKED** | 2026-11-26 | agent | FE code sẵn (`AnalyticsScripts`); Vercel **thiếu** `NEXT_PUBLIC_GA_ID`; tạo GA4 property cần Google sign-in (chưa login) |
| **A0** Clarity hit trên prod | **BLOCKED** | 2026-11-26 | agent | FE code sẵn; Vercel **thiếu** `NEXT_PUBLIC_CLARITY_ID`; Clarity cần Microsoft/Google sign-in |
| **A0** PayOS path Oracle | **DONE** | 2026-11-26 | agent | Webhook kênh `fitme-payment` (12928) → `…/api/v1/webhooks/payos` |
| PayOS reconcile 0 lệch nguy hiểm (30 ngày) | CHƯA | | | Sau traffic thật |
| Winback send success ≥95% | CHƯA | | | Khi bật flag |
| Uptime FE+BE ≥99% (7 ngày) | **STARTED** | 2026-11-26 | agent | Cả 2 monitor **Up** (FE + `fitme-oracle-health`); chưa đủ 7 ngày |
| Try-on success ≥85% (7 ngày) | CHƯA | | | |
| p95 products preview &lt; 800ms | **PASS** | 2026-11-26 | agent | p95 ≈ 557ms (N=20) — `PERF_SMOKE_v1.md` |
| Brand import ≤30 phút | **OK (script)** | 2026-11-26 | agent | CSV→JSON + validate template ~1s; merge/seed/R2 vẫn cần ops brand thật |
| Local theo HANDOVER ≤30 phút | CHƯA | | | Cần máy + Docker + env — blocker `v1.0.0` |
| Sentry nhận event | **DONE** | 2026-11-26 | agent | BE DSN set; VTON smoke sent; FE Production Ready (`110241c`/`dca485a`, DSN in bundle) |
| Secret checklist (bắt buộc) | **DONE*** | 2026-11-26 | agent | Presence tick; Resend/FASHN trống (Gmail/mock) — xem checklist |
| Backup drill | **DONE** | 2026-11-26 | agent | `Drill đã chạy: 2026-11-26` |

## Tuần 4 status (ma trận)

**PARTIAL / A0 BLOCKED:** PayOS webhook Oracle **DONE**. GA4/Clarity **chưa** có ID trên Vercel vì thiếu đăng nhập tài khoản analytics. Không nâng tuần 4 **DONE** đến khi GA/Clarity có hit thật. **Không** tag `v1.0-rc` cho đến khi A0 GA+Clarity DONE (theo đặc tả §3b).

## Tag gate (tóm tắt)

| Tag | Điều kiện còn thiếu |
|-----|---------------------|
| `v1.0-rc` | A0 GA4 + Clarity hit trên prod |
| `v1.0.0` | A0 + handover local ≤30p + các ô §7b còn CHƯA/STARTED theo đặc tả |
