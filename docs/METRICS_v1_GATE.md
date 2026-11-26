# FitMe v1.0 — Sổ đo cổng phát hành

Điền trước `v1.0-rc` / `v1.0.0` theo đặc tả 1.1 §7b.

| Chỉ số | Kết quả | Ngày | Người | Ghi chú |
|---|---|---|---|---|
| **A0** GA4 hit trên prod | **DONE** | 2026-11-26 | agent | `G-BLG4C9HNW6`; runtime verify trên `fitme-ai-mvp.vercel.app` (Ready `fitme-ai-bqkh315sv` / `dpl_9eYYvJw5pAv7Ng8VmMoHRijtVg5r`) |
| **A0** Clarity hit trên prod | **DONE** | 2026-11-26 | agent | `zjry0umcgk`; runtime `window.clarity` + `clarity.ms/tag/zjry0umcgk` trên cùng Ready deploy |
| **A0** PayOS path Oracle | **DONE** | 2026-11-26 | agent | Webhook kênh `fitme-payment` (12928) → `…/api/v1/webhooks/payos` |
| PayOS reconcile 0 lệch nguy hiểm (30 ngày) | **PASS** | 2026-11-27 | agent | Admin `/admin/billing/reconcile?days=30`: **0 đơn** → **0** `PAYOS_PAID_DB_NOT_ACTIVATED` / lệch nguy hiểm. PayOS portal kênh 12928 webhook Oracle vẫn đúng; quota gói hiện `17/100` (lifetime kênh, không tạo lệch DB 30d) |
| Winback send success ≥95% | **N/A** | 2026-11-27 | agent | `FITME_WINBACK_ENABLED` / `fitme.winback.enabled` **false** (mặc định §9) — không đo khi flag off |
| Uptime FE+BE ≥99% (7 ngày) | **STARTED** | 2026-11-26 | agent | UptimeRobot API 2026-11-27: FE `804817724` + BE `804819552` **status=2 (Up)**; `custom_uptime_ratio` 1d–7d = **100.000** cả hai. Monitor tạo 2026-11-26 (~18:45 FE / ~21:35 BE +07). Cửa sổ 7 ngày đủ ≈ **2026-12-03 ~21:35 +07** (~165h còn lại lúc đo). **Không** chấp nhận provisional — §7b yêu cầu đủ 7 ngày |
| Try-on success ≥85% (7 ngày) | **INSUFFICIENT** | 2026-11-27 | agent | Admin dashboard + `/admin/try-on-monitoring`: try-on bắt đầu **0**, preview tạo **0**, không preview lỗi. Không có mẫu success/(success+fail) trong cửa sổ — **không bịa số**. Cùng cửa sổ lịch 7 ngày với uptime |
| p95 products preview &lt; 800ms | **PASS** | 2026-11-26 | agent | p95 ≈ 557ms (N=20) — `PERF_SMOKE_v1.md` |
| Brand import ≤30 phút | **OK (script)** | 2026-11-26 | agent | CSV→JSON + validate template ~1s; merge/seed/R2 vẫn cần ops brand thật |
| Local theo HANDOVER ≤30 phút | **PASS** | 2026-11-27 | agent | Dry-run #4: `.env.local` + `docker-compose.local` postgres/ai-vton + `mvn spring-boot:run` + `npm run dev` → API UP + FE 200 FitMe trong **0.82 phút** (warm cache). Dry-run #1 `docker compose up --build` **FAIL** ~13m (frontend Docker `next/font/google` / turbopack module-not-found) — ghi nợ path README cold build |
| Sentry nhận event | **DONE** | 2026-11-26 | agent | BE DSN set; VTON smoke sent; FE Production Ready (`110241c`/`dca485a`, DSN in bundle) |
| Secret checklist (bắt buộc) | **DONE*** | 2026-11-26 | agent | Presence tick; Resend/FASHN trống (Gmail/mock) — xem checklist |
| Backup drill | **DONE** | 2026-11-26 | agent | `Drill đã chạy: 2026-11-26` |

## Tuần 4 status (ma trận)

**DONE (A0):** PayOS webhook Oracle + GA4 (`G-BLG4C9HNW6`) + Clarity (`zjry0umcgk`) trên Vercel Production 2026-11-26. Re-verify runtime (gtag + Clarity) trên Ready deploy `fitme-ai-bqkh315sv`.

## Tag gate (tóm tắt)

| Tag | Điều kiện còn thiếu |
|-----|---------------------|
| `v1.0-rc` | **TAGGED** (Ops P0 + A0 DONE; gtag/Clarity runtime verified) |
| `v1.0.0` | **Chỉ còn cửa sổ lịch §7b:** uptime 7d (đến ~2026-12-03) + try-on ≥85% trên cùng cửa sổ (hiện 0 mẫu). Không có ngoại lệ provisional trong đặc tả 1.1 — **không tag `v1.0.0` trước khi đủ** |

## Tiến độ v1.0 (ước lượng)

**~98%** — Code-DoD + Ops P0 + A0 + handover ≤30p + PayOS reconcile PASS + winback N/A. **2 hạng mục lịch không rút được hôm nay:** uptime 7d + try-on 7d/mẫu.
