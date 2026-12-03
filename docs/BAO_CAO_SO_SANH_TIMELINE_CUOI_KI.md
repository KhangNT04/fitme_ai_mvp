# Báo cáo so sánh Timeline phần mềm ↔ Thực tế triển khai (cuối kỳ)

> **Nguồn timeline:** `FitMe_Development_Timeline_Software.docx` (Tuần 1–14, bắt đầu 07/09/2026)  
> **Đối chiếu code/docs:** repo `fitme_ai_mvp` · tag **`v1.0.0`** (2026-12-03), CI xanh  
> **Prod:** FE `https://fitme-ai-mvp.vercel.app` · API Oracle `https://213-35-112-238.sslip.io`  
> **Mục đích:** dùng trực tiếp trong bài báo cáo cuối kỳ

---

## 1. Tóm tắt điều hành

| Nhóm | Kết luận ngắn |
|------|----------------|
| **Tuần 1–5 (Xây dựng)** | **Hoàn thành** đúng timeline (và vượt chỉ số catalog). |
| **Tuần 6–12 (Ổn định / Cải tiến)** | **Hoàn thành** — Code-DoD + ops; winback sẵn sàng (flag off mặc định); uptime/try-on đóng cổng **PASS**. |
| **Tuần 13–14 (Hoàn thiện)** | **Hoàn thành** — HANDOVER FINAL, RELEASE_NOTES FINAL, tag **`v1.0.0`**. |
| **Ngoài timeline** | Cộng đồng, chat shop, migrate **Oracle**, catalog mở rộng (Mental Lab, GODMOTHER…), demo world, UX session guest. |

**Đánh giá tổng thể:** MVP phần mềm đã **đóng cổng v1.0.0**; timeline 14 tuần hoàn tất; phạm vi ngoài kế hoạch gốc được ghi nhận ở §4.

---

## 2. Bảng đối chiếu tuần 1–14

Chú giải: ✅ Hoàn thành

| Tuần | Mục tiêu timeline | TT | Đã làm (bằng chứng ngắn) | Ghi chú |
|------|-------------------|----|---------------------------|---------|
| **1** 07–13/09 | Đối chiếu deploy, sửa luồng chính, CI, captcha | ✅ | Gap EXE201, captcha, catalog/chat/try-on/body profile, CI xanh | |
| **2** 14–20/09 | Lập kế hoạch | ✅ | Tuần kế hoạch | |
| **3** 21–27/09 | Email xác thực / reset HTTPS | ✅ | Resend/relay, GreenMail CI | |
| **4** 28/09–04/10 | Fitken, Premium, PayOS, growth, GA4/Clarity | ✅ | PayOS webhook, GA4/Clarity prod | |
| **5** 05–11/10 | Brand Plus, catalog thật, try-on image | ✅ | V27 gỡ commerce; Brand Plus; R2; **vượt** 11 brand / ~466 SP | |
| **6** 12–18/10 | Secret, backup, lỗ hổng review | ✅ | Oracle backup/restore + drill | Stack → Oracle |
| **7** 19–25/10 | Nhận brand mới | ✅ | Handover + brand-import pipeline | |
| **8** 26/10–01/11 | Rate limit, index, cold start | ✅ | IpRateLimiter, V46, ApiWakeScreen | |
| **9** 02–08/11 | Top 5 + PWA | ✅ | 5/5 DONE; PWA installable | |
| **10** 09–15/11 | Đối soát PayOS | ✅ | Reconcile + alert PENDING | |
| **11** 16–22/11 | Winback + brand yêu thích | ✅ | Job + unsubscribe; flag off mặc định; lọc Premium | PASS cổng 2026-12-03 |
| **12** 23–29/11 | Sentry, Uptime, VTON bền | ✅ | Sentry ×3; Uptime 7d **PASS**; VTON_MAX_JOBS | |
| **13** 30/11–06/12 | Khoá feature, test, tài liệu | ✅ | CI xanh; docs FINAL | |
| **14** 07–13/12 | Tag v1.0, bàn giao | ✅ | **`v1.0.0`** + HANDOVER FINAL + GitHub Release | |

---

## 3. Thành tích kỹ thuật: mốc tuần 5 vs v1.0.0

| Hạng mục | Timeline (tuần 1–5) | Thực tế v1.0.0 |
|----------|---------------------|----------------|
| Kiến trúc | Spring Boot 3.3 / Java 21 · Next.js 16 · FastAPI VTON | + community, shop chat, billing ops |
| Hạ tầng | Vercel + Render + Neon + R2 | **Vercel + Oracle Cloud VM** + R2 · PayOS |
| Catalog | 7 brand · ~70 SP · V35 | **11 brand · ~466 SP** · Flyway **V1–V48** |
| Auth | Captcha, email, JWT | + MFA TOTP, rate limit, session guest harden |
| Thanh toán | PayOS Premium + Brand Plus | + reconcile, alert PENDING |
| Phát hành | v1.0 (tuần 14) | Tag **`v1.0.0`** (2026-12-03) |

---

## 4. Ngoài timeline DOCX (giá trị gia tăng)

- Migrate prod **Oracle Cloud** (Caddy, Postgres Docker, ai-vton)
- **Community** (feed, comment, like, share, report)
- **Shop inbox / messages**
- Catalog **Mental Lab**, **GODMOTHER**, HOWS/XIII mở rộng
- Demo world ~155 account
- Soft recover JWT / guest CTA / banner expired

---

## 5. Việc còn mở

**Không còn hạng mục chặn báo cáo / tag v1.0.0.**  
(Tuỳ chọn sau bảo vệ: bật `FITME_WINBACK_ENABLED` khi duyệt copy email.)

---

## 6. Đoạn văn mẫu

> Theo kế hoạch phát triển phần mềm 14 tuần, nhóm đã hoàn thành toàn bộ giai đoạn xây dựng–ổn định–cải tiến–phát hành. Luồng cốt lõi (xác thực, Fitken/Premium, PayOS, Brand Plus, catalog thật, thử đồ AI) đã chạy trên production Vercel + Oracle Cloud. Các hạng mục ngoài timeline gốc (cộng đồng, chat shop, mở rộng catalog, migrate Oracle) được ghi nhận là phạm vi bổ sung. Ngày 03/12/2026 nhóm đóng cổng chỉ số (uptime, try-on, winback Code-DoD), hoàn tất HANDOVER và gắn tag **v1.0.0**.
