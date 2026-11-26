# Superpowers — đặc tả & kế hoạch v1.0

**Phiên bản đặc tả: 1.1** (nâng cấp sau design review → mục tiêu chất lượng đặc tả ≥ 9.5/10).

| Nguyên tắc | Ý |
|---|---|
| Đủ lộ trình Tuần 1–14 | Không bỏ rơi (PWA, brand pipeline, cold-start…) |
| Ưu tiên hướng hiện tại | P0 prod/tiền/AI → P1 surface đang ship → P2 đủ timeline |
| Code-DoD ≠ Ops-DoD | Merge CI ≠ Sentry/Uptime/drill/secret xong |
| Đo được chỉ số gốc | `METRICS_v1_GATE.md` + `PERF_SMOKE_v1.md` trước tag |
| Hai tầng tag | `v1.0-rc` (P0+P1) → `v1.0.0` (+P2 + sổ đo) |

| Tài liệu | Vai trò |
|---|---|
| [specs/2026-11-26-fitme-v1-completion-design.md](./specs/2026-11-26-fitme-v1-completion-design.md) | Đặc tả 1.1 — **chốt trước** |
| [plans/2026-11-26-fitme-v1-completion-plan.md](./plans/2026-11-26-fitme-v1-completion-plan.md) | Checklist A0→D6 + `[C]`/`[O]` |

Chưa code đến khi trả lời **OK mặc định** (hoặc chỉnh §9).