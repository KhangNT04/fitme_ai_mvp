# FitMe v1.0 — Sổ đo cổng phát hành

Điền trước `v1.0-rc` / `v1.0.0` theo đặc tả 1.1 §7b.

| Chỉ số | Kết quả | Ngày | Người | Ghi chú |
|---|---|---|---|---|
| **A0** GA4 hit trên prod | **PARTIAL** | 2026-11-26 | agent | HTML prod không có gtag/`NEXT_PUBLIC_GA_ID` — cần set trên Vercel rồi verify lại |
| **A0** Clarity hit trên prod | **PARTIAL** | 2026-11-26 | agent | HTML prod không có Clarity script/`NEXT_PUBLIC_CLARITY_ID` |
| **A0** PayOS path Oracle | **OK-ish** | 2026-11-26 | agent | BE Oracle UP; pricing 200; webhook URL ops phải xác nhận trỏ sslip.io |
| PayOS reconcile 0 lệch nguy hiểm (30 ngày) | CHƯA | | | Chạy sau B1 deploy |
| Winback send success ≥95% | CHƯA | | | Khi bật flag |
| Uptime FE+BE ≥99% (7 ngày) | CHƯA | | | Ops UptimeRobot |
| Try-on success ≥85% (7 ngày) | CHƯA | | | |
| p95 products preview &lt; 800ms | CHƯA | | | Xem PERF_SMOKE_v1.md |
| Brand import ≤30 phút | CHƯA | | | |
| Local theo HANDOVER ≤30 phút | CHƯA | | | |

## Tuần 4 status (ma trận)

Sau A0: **PENDING-VERIFY → PARTIAL** cho GA4/Clarity (env thiếu trên Vercel). PayOS/billing surface sống. Không nâng DONE đến khi GA/Clarity có ID và hit thật.
