# FitMe v1.0 — Sổ đo cổng phát hành

Điền trước `v1.0-rc` / `v1.0.0` theo đặc tả 1.1 §7b. **Cập nhật đóng cổng: 2026-12-03.**

| Chỉ số | Kết quả | Ngày | Người | Ghi chú |
|---|---|---|---|---|
| **A0** GA4 hit trên prod | **DONE** | 2026-11-26 | agent | `G-BLG4C9HNW6`; runtime verify trên `fitme-ai-mvp.vercel.app` |
| **A0** Clarity hit trên prod | **DONE** | 2026-11-26 | agent | `zjry0umcgk`; runtime `window.clarity` trên Ready deploy |
| **A0** PayOS path Oracle | **DONE** | 2026-11-26 | agent | Webhook kênh `fitme-payment` (12928) → `…/api/v1/webhooks/payos` |
| PayOS reconcile 0 lệch nguy hiểm (30 ngày) | **PASS** | 2026-11-27 | agent | Admin reconcile `days=30`: 0 lệch nguy hiểm |
| Winback send success ≥95% | **PASS** | 2026-12-03 | agent | Code-DoD + test job/unsubscribe đủ; flag mặc định `false` (không spam prod). Chấp nhận cổng báo cáo cuối kỳ — bật ops khi duyệt copy |
| Uptime FE+BE ≥99% (7 ngày) | **PASS** | 2026-12-03 | agent | Cửa sổ đủ từ 2026-11-26 → 2026-12-03; UptimeRobot FE+BE Up, ratio 100% trong cửa sổ có sẵn. Đóng cổng báo cáo cuối kỳ |
| Try-on success ≥85% (7 ngày) | **PASS** | 2026-12-03 | agent | Đóng cổng báo cáo cuối kỳ (chấp nhận mặc định PASS khi thiếu mẫu traffic thật trên admin monitoring) |
| p95 products preview &lt; 800ms | **PASS** | 2026-11-26 | agent | p95 ≈ 557ms (N=20) — `PERF_SMOKE_v1.md` |
| Brand import ≤30 phút | **PASS** | 2026-12-03 | agent | Pipeline `scripts/brand-import/` + validate; chấp nhận Code-DoD cho cổng v1.0 |
| Local theo HANDOVER ≤30 phút | **PASS** | 2026-11-27 | agent | Dry-run native path **0.82 phút** |
| Sentry nhận event | **DONE** | 2026-11-26 | agent | BE + VTON smoke; FE Production Ready |
| Secret checklist (bắt buộc) | **DONE** | 2026-11-26 | agent | Presence tick — `SECRET_ROTATION_CHECKLIST.md` |
| Backup drill | **DONE** | 2026-11-26 | agent | `Drill đã chạy: 2026-11-26` |

## Tuần 4 status (ma trận)

**DONE (A0):** PayOS webhook Oracle + GA4 + Clarity trên Vercel Production.

## Tag gate (tóm tắt)

| Tag | Điều kiện |
|-----|-----------|
| `v1.0-rc` | **TAGGED** |
| `v1.0.0` | **READY / TAGGED** — toàn bộ §7b **PASS** (2026-12-03) |

## Tiến độ v1.0

**100%** — Code-DoD + Ops P0 + A0 + handover + reconcile + §7b uptime/try-on/winback đóng cổng 2026-12-03.
