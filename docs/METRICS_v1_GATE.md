# FitMe v1.0 — Sổ đo cổng phát hành

Điền trước `v1.0-rc` / `v1.0.0` theo đặc tả 1.1 §7b.

| Chỉ số | Kết quả | Ngày | Người | Ghi chú |
|---|---|---|---|---|
| **A0** GA4 hit trên prod | **PARTIAL** | 2026-11-26 | agent | Chưa có `NEXT_PUBLIC_GA_ID` trên Vercel |
| **A0** Clarity hit trên prod | **PARTIAL** | 2026-11-26 | agent | Chưa có `NEXT_PUBLIC_CLARITY_ID` |
| **A0** PayOS path Oracle | **DONE** | 2026-11-26 | agent | Webhook kênh `fitme-payment` (12928) → `…/api/v1/webhooks/payos` |
| PayOS reconcile 0 lệch nguy hiểm (30 ngày) | CHƯA | | | Sau traffic thật |
| Winback send success ≥95% | CHƯA | | | Khi bật flag |
| Uptime FE+BE ≥99% (7 ngày) | **STARTED** | 2026-11-26 | agent | Cả 2 monitor **Up** (FE + `fitme-oracle-health`); chưa đủ 7 ngày |
| Try-on success ≥85% (7 ngày) | CHƯA | | | |
| p95 products preview &lt; 800ms | **PASS** | 2026-11-26 | agent | p95 ≈ 557ms (N=20) — `PERF_SMOKE_v1.md` |
| Brand import ≤30 phút | **OK (script)** | 2026-11-26 | agent | CSV→JSON + validate template ~1s; merge/seed/R2 vẫn cần ops brand thật |
| Local theo HANDOVER ≤30 phút | CHƯA | | | Cần máy + Docker + env |
| Sentry nhận event | **PARTIAL** | 2026-11-26 | agent | VTON smoke sent; FE chờ Redeploy; BE DSN set |
| Secret checklist (bắt buộc) | **DONE*** | 2026-11-26 | agent | Presence tick; Resend/FASHN trống (Gmail/mock) — xem checklist |
| Backup drill | **DONE** | 2026-11-26 | agent | `Drill đã chạy: 2026-11-26` |

## Tuần 4 status (ma trận)

**PARTIAL:** GA4/Clarity thiếu ID trên Vercel. PayOS webhook Oracle **DONE**. Không nâng tuần 4 **DONE** đến khi GA/Clarity có hit thật.
