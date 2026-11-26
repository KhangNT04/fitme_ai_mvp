# FitMe v1.0 — Sổ đo cổng phát hành

Điền trước `v1.0-rc` / `v1.0.0` theo đặc tả 1.1 §7b.

| Chỉ số | Kết quả | Ngày | Người | Ghi chú |
|---|---|---|---|---|
| **A0** GA4 hit trên prod | **DONE** | 2026-11-26 | agent | `G-BLG4C9HNW6`; runtime verify trên `fitme-ai-mvp.vercel.app` (Ready `fitme-ai-bqkh315sv` / `dpl_9eYYvJw5pAv7Ng8VmMoHRijtVg5r`) |
| **A0** Clarity hit trên prod | **DONE** | 2026-11-26 | agent | `zjry0umcgk`; runtime `window.clarity` + `clarity.ms/tag/zjry0umcgk` trên cùng Ready deploy |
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

**DONE (A0):** PayOS webhook Oracle + GA4 (`G-BLG4C9HNW6`) + Clarity (`zjry0umcgk`) trên Vercel Production 2026-11-26. Re-verify runtime (gtag + Clarity) trên Ready deploy `fitme-ai-bqkh315sv`.

## Tag gate (tóm tắt)

| Tag | Điều kiện còn thiếu |
|-----|---------------------|
| `v1.0-rc` | **TAGGED** (Ops P0 + A0 DONE; gtag/Clarity runtime verified) |
| `v1.0.0` | handover local ≤30p + các ô §7b còn CHƯA/STARTED (uptime 7d, reconcile, …) |
