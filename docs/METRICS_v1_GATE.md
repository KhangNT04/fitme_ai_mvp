# FitMe v1.0 — Sổ đo cổng phát hành

Điền trước `v1.0-rc` / `v1.0.0` theo đặc tả 1.1 §7b.

| Chỉ số | Kết quả | Ngày | Người | Ghi chú |
|---|---|---|---|---|
| **A0** GA4 hit trên prod | **PARTIAL** | 2026-11-26 | agent | Không có gtag thật (regex dính CSS `g-background`). Cần `NEXT_PUBLIC_GA_ID` trên Vercel |
| **A0** Clarity hit trên prod | **PARTIAL** | 2026-11-26 | agent | Không có Clarity script / `NEXT_PUBLIC_CLARITY_ID` |
| **A0** PayOS path Oracle | **PARTIAL** | 2026-11-26 | agent | API UP trên IP mới; PayOS dashboard OTP/Casso — webhook chưa xác nhận trong UI |
| PayOS reconcile 0 lệch nguy hiểm (30 ngày) | CHƯA | | | Sau deploy code B1 lên Oracle |
| Winback send success ≥95% | CHƯA | | | Khi bật flag |
| Uptime FE+BE ≥99% (7 ngày) | **STARTED** | 2026-11-26 | agent | UptimeRobot: FE `fitme-ai-mvp.vercel.app` **Up**; thêm monitor BE health còn lại |
| Try-on success ≥85% (7 ngày) | CHƯA | | | |
| p95 products preview &lt; 800ms | **PASS** | 2026-11-26 | agent | p95 ≈ 557ms (N=20) — `PERF_SMOKE_v1.md` |
| Brand import ≤30 phút | **OK (script)** | 2026-11-26 | agent | CSV→JSON + validate template ~1s; merge/seed/R2 vẫn cần ops brand thật |
| Local theo HANDOVER ≤30 phút | CHƯA | | | Cần máy + Docker + env |

## Tuần 4 status (ma trận)

Sau A0: **PENDING-VERIFY → PARTIAL** cho GA4/Clarity (env thiếu trên Vercel). PayOS/billing surface sống. Không nâng DONE đến khi GA/Clarity có ID và hit thật.
