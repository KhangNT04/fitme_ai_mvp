# Implementation status — 2026-11-26 (ops update) · refresh 2026-11-27

## Code-DoD

Đã push `main` (`c612c98`…`dca485a`). Full CI xanh trên `dca485a` (E2E 131 passed). Rate-limit bump cho shared-IP runner.

## Ops đã làm (2026-11-26 → 2026-11-27)

| Hạng mục | Kết quả |
|----------|---------|
| Oracle VM | **Running** — public IP **`213.35.112.238`** |
| API health | **UP** — `https://213-35-112-238.sslip.io/actuator/health` |
| Containers | backend / ai-vton / postgres / caddy **healthy** |
| Flyway prod | **V47** (deploy `851ceab`) |
| `.env.oracle` | `FITME_API_DOMAIN=213-35-112-238.sslip.io` |
| Vercel FE→API | `BACKEND_INTERNAL_URL` trỏ Oracle; FE Sentry Production Ready `110241c`+`dca485a` (DSN in bundle, `__SENTRY__` runtime) |
| Backup drill | **DONE** — `Drill đã chạy: 2026-11-26` |
| Perf smoke | p95 products **~557ms** (PASS) |
| UptimeRobot | FE + API **Up** 100% trong cửa sổ có sẵn; monitor từ 2026-11-26 — **chưa đủ 7 ngày** (đủ ≈ 2026-12-03) |
| PayOS webhook | **DONE** — kênh `fitme-payment` (12928) → Oracle |
| PayOS reconcile 30d | **PASS** 2026-11-27 — admin `days=30`: 0 đơn / 0 lệch nguy hiểm |
| Sentry | Org **FitMe** (US): BE + VTON smoke; FE Production Ready |
| GA4 / Clarity (A0) | **DONE** — `G-BLG4C9HNW6` + `zjry0umcgk` |
| Local HANDOVER ≤30p | **PASS** 2026-11-27 — **0.82 phút** (local native path) |
| Winback | **N/A** — flag off |

## A0 chi tiết (DONE)

- GA4 Measurement ID: `G-BLG4C9HNW6` (property FitMe / stream FitMe Web → `fitme-ai-mvp.vercel.app`)
- Clarity Project ID: `zjry0umcgk`
- Vercel Production: `NEXT_PUBLIC_GA_ID` + `NEXT_PUBLIC_CLARITY_ID` (Config) set 2026-11-26
- Prod re-verify 2026-11-26: Ready `fitme-ai-bqkh315sv` (`dpl_9eYYvJw5pAv7Ng8VmMoHRijtVg5r`) — `gtag` + `window.clarity` + both IDs in runtime DOM

## Còn lại → `v1.0.0` (~98%)

1. Tag **`v1.0-rc`** — **DONE** (annotated, pushed @ `15ecab7`).
2. Tag **`v1.0.0`** — **chưa**: chỉ còn **cửa sổ lịch §7b**:
   - Uptime FE+BE ≥99% **đủ 7 ngày** (STARTED 2026-11-26; đủ ≈ **2026-12-03 ~21:35 +07**)
   - Try-on success ≥85% **7 ngày** — hiện **0 mẫu** trên admin monitoring (INSUFFICIENT; không bịa số)
3. Sau khi §7b đủ: HANDOVER → **FINAL**, annotated tag `v1.0.0`, GitHub Release từ `RELEASE_NOTES_v1.0.md`.

**Không** có ngoại lệ provisional trong đặc tả 1.1 — không tag sớm.
