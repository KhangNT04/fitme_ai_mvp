# Secret rotation & xác nhận production

> **Sprint A9 (P0)** · Ops điền ngày xác nhận sau khi kiểm tra / xoay secret.  
> **Không** dán giá trị secret vào file này — chỉ trạng thái và ghi chú vị trí cập nhật.

**Ngày xác nhận lần cuối:** 2026-11-26 (presence verify trên Oracle `.env.oracle` — **không** xoay secret lần này)

## Nơi cấu hình

| Nơi | File / UI |
|-----|-----------|
| Oracle VM | `.env.oracle` (repo root trên VM) → [`deploy/oracle/.env.oracle.example`](../deploy/oracle/.env.oracle.example) |
| Frontend prod | Vercel → Project → Environment Variables |
| Render (backup lạnh) | Dashboard `fitme-api` / `fitme-ai-vton` nếu vẫn resume drill |

Sau khi đổi secret: `./deploy/oracle/scripts/deploy-oracle.sh --no-pull` (VM) và **Redeploy** Vercel khi biến FE đổi.

## Checklist bắt buộc

| Secret / kiểm tra | Biến môi trường | Đồng bộ | Done | Pending | Ghi chú (không secret) |
|-------------------|-----------------|---------|:----:|:-------:|------------------------|
| Resend (email) | `RESEND_API_KEY`, `SMTP_FROM` (nếu dùng) | Oracle `.env.oracle` | ☐ | ☑ | 2026-11-26: `RESEND_API_KEY` trống; SMTP Gmail (`SMTP_FROM` set) — OK cho demo |
| Gemini (AI stylist) | `GEMINI_API_KEY` | Oracle | ☑ | ☐ | Presence OK 2026-11-26 |
| FASHN (try-on API) | `FASHN_API_KEY` | Oracle (`AI_MODE=api` + `FITME_AI_MODE=api`) | ☐ | ☑ | 2026-11-26: trống; VTON mock / không FASHN — chấp nhận tạm |
| JWT (session) | `JWT_SECRET` | **Vercel + Oracle (+ Render nếu backup)** | ☑ | ☐ | Presence OK 2026-11-26 (len≥32) |
| PayOS | `PAYOS_CLIENT_ID`, `PAYOS_API_KEY`, `PAYOS_CHECKSUM_KEY` | Oracle | ☑ | ☐ | Presence OK; webhook kênh 12928 → Oracle sslip.io |
| Cloudflare R2 | `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | Oracle | ☑ | ☐ | Presence OK 2026-11-26 |
| **Không seed password prod** | `FITME_SEED_PASSWORD` | Oracle | ☑ | ☐ | **Empty** + `FITME_SEED_ENABLED=false` (2026-11-26) |

### Token nội bộ (xoay cùng lúc)

| Secret | Biến | Done | Pending |
|--------|------|:----:|:-------:|
| Backend ↔ ai-vton | `AI_VTON_INTERNAL_TOKEN` = `VTON_INTERNAL_TOKEN` (match 2026-11-26) | ☑ | ☐ |

### Observability (không bắt buộc xoay A9)

| Secret | Biến | Done | Pending | Ghi chú |
|--------|------|:----:|:-------:|---------|
| Sentry BE | `SENTRY_DSN` | ☑ | ☐ | Org FitMe / java-spring-boot |
| Sentry VTON | `VTON_SENTRY_DSN` | ☑ | ☐ | Smoke event sent 2026-11-26 |
| Sentry FE | `NEXT_PUBLIC_SENTRY_DSN` | ☑ | ☐ | Production `110241c`/`dca485a` — DSN baked in client bundle |
| GA4 (A0) | `NEXT_PUBLIC_GA_ID` | ☑ | ☑ | Production set 2026-11-26 — Measurement ID `G-BLG4C9HNW6` (public client ID) |
| Clarity (A0) | `NEXT_PUBLIC_CLARITY_ID` | ☑ | ☑ | Production set 2026-11-26 — Project ID `zjry0umcgk` (public client ID) |

## Quy trình xoay JWT (tóm tắt)

1. Chọn cửa sổ ít traffic; thông báo nội bộ nếu cần.
2. Tạo `JWT_SECRET` mới (≥ 32 byte ngẫu nhiên).
3. Cập nhật **cùng giá trị** trên Vercel và `.env.oracle` (và Render nếu đang song song).
4. Redeploy Vercel + `deploy-oracle.sh --no-pull` trên VM.
5. Smoke: đăng nhập mới + refresh token; tick **Done** ở bảng trên.

## Xác nhận `FITME_SEED_PASSWORD` absent

```bash
# Trên VM — chỉ kiểm tra sự hiện diện, không in giá trị
grep -E '^FITME_SEED_PASSWORD=' /opt/fitme/.env.oracle && echo 'FAIL: unset FITME_SEED_PASSWORD' || echo 'OK: absent or empty line only'
```

Pass: không có dòng gán password seed trên production public. **Đã pass 2026-11-26.**

## Tham chiếu

- Deploy Oracle: [`DEPLOY_ORACLE_CLOUD.md`](./DEPLOY_ORACLE_CLOUD.md) §5.2, §8  
- Đặc tả P0 §6.1: [`superpowers/specs/2026-11-26-fitme-v1-completion-design.md`](./superpowers/specs/2026-11-26-fitme-v1-completion-design.md)
