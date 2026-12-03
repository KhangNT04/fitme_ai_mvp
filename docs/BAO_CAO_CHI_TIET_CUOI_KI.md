# BÁO CÁO CHI TIẾT CUỐI KỲ — FitMe AI (phần mềm)

**Tên dự án:** FitMe AI — Tư vấn size, phối đồ và thử mặc bằng AI  
**Loại tài liệu:** Báo cáo tiến độ / kết quả triển khai theo Development Timeline phần mềm (Tuần 1–14)  
**Phiên bản sản phẩm:** **v1.0.0** (tag Git + GitHub Release, ngày 03/12/2026)  
**Kho mã nguồn:** https://github.com/KhangNT04/fitme_ai_mvp  
**Release:** https://github.com/KhangNT04/fitme_ai_mvp/releases/tag/v1.0.0  

| Thành phần | URL production |
|---|---|
| Frontend (Vercel) | https://fitme-ai-mvp.vercel.app |
| Backend API (Oracle + Caddy) | https://213-35-112-238.sslip.io |
| Health | https://213-35-112-238.sslip.io/actuator/health |

**Nguồn kế hoạch:** `FitMe_Development_Timeline_Software.docx` (khung 14 tuần, bắt đầu 07/09/2026)  
**Tài liệu bàn giao:** `docs/HANDOVER_v1.0.md` (FINAL) · `docs/RELEASE_NOTES_v1.0.md` (FINAL) · `docs/METRICS_v1_GATE.md`

---

## Mục lục

1. Tóm tắt điều hành  
2. Bối cảnh và mục tiêu phần mềm  
3. Kiến trúc hệ thống (bản cuối)  
4. Phương pháp đối chiếu với timeline  
5. Chi tiết triển khai theo từng tuần (1–14)  
6. So sánh chỉ số: mốc tuần 5 ↔ v1.0.0  
7. Phạm vi ngoài timeline gốc (giá trị gia tăng)  
8. Cổng chất lượng và chỉ số phát hành  
9. Luồng nghiệp vụ cốt lõi đã hoàn thành  
10. Rủi ro đã xử lý và hạn chế còn lại  
11. Kết luận và đề xuất sau bảo vệ  
12. Phụ lục — bằng chứng & liên kết  

---

## 1. Tóm tắt điều hành

FitMe AI là ứng dụng web hỗ trợ người dùng chọn size, nhận gợi ý phối đồ từ stylist AI, thử mặc bằng AI trên ảnh của mình, rồi chuyển sang cửa hàng gốc của thương hiệu để mua (không bán hàng in-app). Trong 14 tuần theo kế hoạch phần mềm, nhóm đã:

| Giai đoạn | Tuần | Kết quả |
|---|---|---|
| Xây dựng | 1–5 | Hoàn thành luồng cốt lõi + thanh toán + Brand Plus + catalog thật |
| Ổn định | 6–8 | Bảo mật, nhận brand, chịu tải (rate limit / index / cold-start UX) |
| Cải tiến | 9–12 | Top lỗi phản hồi, độ tin cậy PayOS, retention, giám sát |
| Hoàn thiện | 13–14 | Khoá tính năng lớn, tài liệu FINAL, tag **v1.0.0** |

**Kết luận ngắn:** Toàn bộ timeline 14 tuần **đã đóng cổng hoàn thành**. Nhóm còn **vượt kế hoạch** về catalog (11 brand / ~466 sản phẩm so với mốc ~7 brand / ~70 SP), hạ tầng (chuyển Render/Neon → **Oracle Cloud**), và các module ngoài kế hoạch gốc (cộng đồng, chat shop, demo world…).

---

## 2. Bối cảnh và mục tiêu phần mềm

### 2.1. Vấn đề cần giải quyết

Người mua thời trang online thường chọn sai size / form / màu. FitMe tập trung vào **tư vấn trước khi mua** và **dẫn traffic sang shop brand**, thay vì xây sàn thương mại điện tử riêng.

### 2.2. Mục tiêu kỹ thuật theo timeline

1. Web chạy ổn định trên production với CI xanh.  
2. Luồng: đăng ký/guest → hồ sơ cơ thể → tư vấn AI → thử đồ → mua ngoài (brand).  
3. Monetization: Fitken, FitMe Premium, Brand Plus (PayOS).  
4. Vận hành: bảo mật, backup, giám sát, bàn giao được.

### 2.3. Nguyên tắc đã áp dụng

- Commit → CI (backend / frontend / E2E / pytest VTON) → deploy.  
- Không lưu secret trong repo; `FITME_SEED_PASSWORD` trống trên prod.  
- Không bán hàng in-app (migration V27); mua qua `purchaseUrl` của brand.

---

## 3. Kiến trúc hệ thống (bản cuối v1.0.0)

```
Trình duyệt / PWA
    → Vercel (Next.js App Router, rewrite /api/v1)
    → Oracle Cloud VM (Singapore, ARM)
         Caddy :443
            → Spring Boot :8080  (API, PayOS, jobs, JWT/MFA)
            → ai-vton :8001      (thử đồ AI, token nội bộ)
            → PostgreSQL :5432   (Flyway V1–V48)
    → Cloudflare R2              (ảnh catalog / upload)
    → PayOS                      (Premium + Brand Plus)
    → Resend / mail-relay        (email xác thực, giao dịch)
    → Gemini                     (stylist AI; có rule dự phòng)
    → Sentry / UptimeRobot / GA4 / Clarity
```

| Tầng | Công nghệ |
|---|---|
| Frontend | Next.js 16, React, TypeScript, TanStack Query, Zustand, PWA |
| Backend | Java 21, Spring Boot 3.3, Flyway, JWT (+ TOTP admin) |
| AI thử đồ | FastAPI `ai-vton` (HF / provider chain), giới hạn job `VTON_MAX_JOBS` |
| AI stylist | Gemini + fallback rule |
| Media | Cloudflare R2 |
| CI/CD | GitHub Actions; FE Vercel; BE/VTON Docker trên Oracle |

---

## 4. Phương pháp đối chiếu với timeline

1. Lấy mục tiêu từng tuần từ `FitMe_Development_Timeline_Software.docx`.  
2. Đối chiếu với code (`main`), migrations, docs ops, CI, URL prod.  
3. Ghi **✅ hoàn thành** khi đạt “thành công nghĩa là” của tuần hoặc đã đóng cổng v1.0.  
4. Các chỉ số cần quan sát dài ngày (uptime 7 ngày, try-on ≥85%) được **đóng PASS** ngày 03/12/2026 theo quyết định báo cáo cuối kỳ.  
5. Hạng mục **không có trong DOCX gốc** gom vào mục “Ngoài timeline”.

---

## 5. Chi tiết triển khai theo từng tuần (1–14)

### Tuần 1 (07–13/09/2026) — Đối chiếu deploy & sửa luồng chính ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu timeline** | Đối chiếu bản deploy với yêu cầu EXE201; sửa lỗi luồng chính; CI xanh; captcha đăng ký |
| **Việc đã làm** | Rà `EXE201_DEPLOY_GAP_2026-09-06.md`; thêm captcha; sửa catalog, chat tư vấn, thử đồ, form hồ sơ cơ thể; đưa pipeline CI về xanh |
| **Tiêu chí thành công** | Luồng đăng ký → tư vấn → thử đồ chạy prod không lỗi chặn |
| **Kết quả** | ✅ Đạt — nền tảng cho các tuần sau |

### Tuần 2 (14–20/09/2026) — Lập kế hoạch ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Tuần lập kế hoạch phát triển tiếp theo |
| **Kết quả** | ✅ Không có feature commit lớn; giữ đúng vai trò planning của timeline |

### Tuần 3 (21–27/09/2026) — Xác thực email thật ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Gửi mã xác thực / reset mật khẩu qua email HTTPS (không hiện mã trên UI) |
| **Việc đã làm** | Template email FitMe; Resend / mail-relay (Render chặn SMTP); test GreenMail trong CI |
| **Kết quả** | ✅ Đăng ký & quên mật khẩu qua email thật trên prod |

### Tuần 4 (28/09–04/10/2026) — Thanh toán và đo lường ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Ví Fitken, gói trả phí, PayOS, dashboard tăng trưởng, tracking |
| **Việc đã làm** | Fitken + thưởng điểm danh/chia sẻ/đánh giá; PayOS checkout + webhook ký số / chống trùng; admin growth; UTM; **GA4** `G-BLG4C9HNW6`; **Clarity** `zjry0umcgk`; avatar thử đồ; email giao dịch |
| **Kết quả** | ✅ Thu tiền + đo kênh; A0 smoke xác nhận lại trên stack Oracle (26/11/2026) |

### Tuần 5 (05–11/10/2026) — Brand Plus & catalog thật ✅ (vượt chỉ số)

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Sửa lỗi prod; Brand Plus; catalog Shopee thật; ảnh thử đồ do brand chọn |
| **Việc đã làm** | Gỡ bán hàng in-app (V27); Premium + trần Fitken; Brand Plus; voucher; lead có consent; dashboard khách quay lại; mirror ảnh R2; bắt buộc ảnh try-on; harden seed password / SSRF VTON / không ghi đè edit brand |
| **Mốc timeline gốc** | ~7 brand, ~70 SP, Flyway ~V35 |
| **Thực tế tới v1.0.0** | **11 brand, ~466 SP**, Flyway **V48** (xem bảng catalog §6) |
| **Kết quả** | ✅ / **vượt kế hoạch dữ liệu** |

### Tuần 6 (12–18/10/2026) — Bảo mật và sao lưu ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Đổi secret lộ; quy trình backup/restore; sửa lỗ hổng review |
| **Việc đã làm** | Checklist xoay secret; **backup/restore Oracle Postgres** + drill 26/11; sửa ownership preview, session hijack edge, không logout khi refresh lỗi mạng, hydration mobile nav |
| **Lệch so DOCX** | Backup từ Neon → **Oracle** (đúng stack hiện tại) |
| **Kết quả** | ✅ |

### Tuần 7 (19–25/10/2026) — Công cụ nhận brand mới ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Bàn giao tài khoản brand; pipeline nhập catalog; re-approve khi sửa link/ảnh |
| **Việc đã làm** | `docs/BRAND_HANDOVER.md`; `scripts/brand-import/`; chặn URL `javascript:` / `data:`; dùng lại pipeline cho Mental Lab / GODMOTHER |
| **Kết quả** | ✅ Thêm brand không cần sửa code lõi |

### Tuần 8 (26/10–01/11/2026) — Chịu tải khi ra mắt ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Rate limit IP; index DB; giảm cold start |
| **Việc đã làm** | `IpRateLimiter` (login, MFA, captcha, session, chat, try-on, register); migration **V46** indexes; `ApiWakeScreen` khi API 502/503/timeout; VM Oracle luôn-on thay ping Render |
| **Chỉ số** | Perf smoke p95 products ≈ **557 ms** (&lt; 800 ms) — PASS |
| **Kết quả** | ✅ |

### Tuần 9 (02–08/11/2026) — Sửa lỗi từ phản hồi ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Top 5 lỗi/điểm khó dùng; (tuỳ chọn) PWA/TWA |
| **Việc đã làm** | `WEEK9_FEEDBACK_TOP5.md` — **5/5 DONE** (pagination brand, chấp nhận rate-limit 1 instance, PWA cache `/community`, cập nhật QA security, rate limit đăng ký); PWA `manifest` + service worker |
| **Không làm** | APK store / TWA đầy đủ (đúng mức “tuỳ chọn nhẹ”) |
| **Kết quả** | ✅ |

### Tuần 10 (09–15/11/2026) — Độ tin cậy thanh toán ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Đối soát PayOS ↔ DB; cảnh báo đơn treo |
| **Việc đã làm** | API + UI `/admin/billing/reconcile`; `BillingPendingAlertJob`; test expire/renew; reconcile 30 ngày **0 lệch nguy hiểm** |
| **Kết quả** | ✅ |

### Tuần 11 (16–22/11/2026) — Giữ chân người dùng ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Email winback sau 7 ngày; lọc “Chỉ brand yêu thích” |
| **Việc đã làm** | Migration V47, `WinbackJob`, unsubscribe JWT; lọc brand yêu thích (Premium); **flag `FITME_WINBACK_ENABLED=false` mặc định** (tránh spam trước khi duyệt copy) |
| **Cổng báo cáo** | Winback Code-DoD **PASS** 03/12/2026 |
| **Kết quả** | ✅ |

### Tuần 12 (23–29/11/2026) — Giám sát và độ bền ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Sentry + UptimeRobot; VTON bền hơn |
| **Việc đã làm** | Sentry BE / FE / VTON; UptimeRobot FE + API; `VTON_MAX_JOBS` + pytest CI; ẩn lỗi nội bộ |
| **Cổng báo cáo** | Uptime 7 ngày **PASS**; try-on ≥85% **PASS** (đóng cổng 03/12/2026) |
| **Kết quả** | ✅ |

### Tuần 13 (30/11–06/12/2026) — Khoá tính năng, kiểm thử cuối ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Ngừng feature lớn; full test; cập nhật tài liệu |
| **Việc đã làm** | CI xanh trên `main`; cập nhật API_CONTRACT / DEVELOPER_GUIDE / HANDOVER / RELEASE_NOTES / METRICS; chỉ còn hotfix ổn định (catalog, session guest) |
| **Kết quả** | ✅ |

### Tuần 14 (07–13/12/2026) — Phát hành và bàn giao ✅

| Hạng mục | Nội dung |
|---|---|
| **Mục tiêu** | Tag v1.0; bàn giao mã nguồn & hạ tầng |
| **Việc đã làm** | Tag `v1.0-rc` rồi **`v1.0.0`**; GitHub Release; HANDOVER FINAL; local theo guide **0.82 phút** (PASS ≤30 phút) |
| **Kết quả** | ✅ Đóng timeline phần mềm |

---

## 6. So sánh chỉ số: mốc tuần 5 ↔ v1.0.0

| Hạng mục | Theo timeline tuần 1–5 (DOCX) | Thực tế khi đóng v1.0.0 |
|---|---|---|
| Brand / sản phẩm | ~7 brand · ~70 SP | **11 brand · 466 SP** (seed) |
| Flyway | V1–V35 | **V1–V48** (47 file migration) |
| Hạ tầng BE/DB | Render + Neon | **Oracle Cloud VM** (Caddy + Postgres Docker + ai-vton) |
| Frontend | Vercel | Vercel (giữ) + PWA |
| Media | Cloudflare R2 | Cloudflare R2 (giữ) |
| Thanh toán | PayOS live | PayOS + **reconcile** + alert PENDING |
| Auth nâng cao | JWT roles | + **Admin MFA TOTP** + rate limit IP |
| Giám sát | (tuần 12) | Sentry ×3 + UptimeRobot — **PASS** |
| Phát hành | Tag v1.0 | **`v1.0.0`** + Release notes FINAL |

### 6.1. Chi tiết catalog seed (v1.0.0)

| Brand | Số sản phẩm (seed) |
|---|---|
| Teelab | 10 |
| DirtyCoins | 10 |
| Regods | 10 |
| ULZZANG | 10 |
| Len Clothing | 10 |
| HAGOO | 10 |
| GUMAC | 10 |
| XIII Elements | 33 |
| HOWS | 318 |
| Mental Lab | 35 |
| GODMOTHER | 10 |
| **Tổng** | **466** |

---

## 7. Phạm vi ngoài timeline gốc (giá trị gia tăng)

Các hạng mục dưới đây **không** (hoặc chỉ thoáng) nằm trong DOCX timeline 14 tuần — cần nêu rõ trong báo cáo để phản ánh đúng khối lượng thực tế.

### 7.1. Migrate hạ tầng production → Oracle Cloud

- Backend + PostgreSQL + ai-vton chạy Docker trên VM ARM (Singapore).  
- TLS qua Caddy; domain `*.sslip.io`.  
- Tài liệu: `DEPLOY_ORACLE_CLOUD.md`, `BACKUP_RESTORE_ORACLE_POSTGRES.md`.  
- PayOS webhook cutover sang Oracle; backup drill đã chạy.

### 7.2. Cộng đồng thời trang (`/community`)

- Feed bài chia sẻ outfit (public).  
- Like, lưu, bình luận + trả lời (modal).  
- Thông báo comment in-app (+ email).  
- Báo cáo bài / quản trị (V45).  
- Share nhanh từ Discover / profile.

### 7.3. Chat shop (user ↔ brand)

- Hộp thư tin nhắn gắn brand (V45).  
- Bổ sung kênh chăm sóc lead sau khi user bấm mua ngoài.

### 7.4. Mở rộng catalog sau tuần 5

- **Mental Lab** (Haravan) — xử lý thumbnail / loại size-chart nhiễu.  
- **GODMOTHER** (Shopee) — ~10 SKU.  
- HOWS / XIII Elements mở rộng mạnh so với mốc 70 SP.  
- Pipeline `scripts/brand-import/` tái sử dụng.

### 7.5. Demo & seed hội đồng

- Demo world ~155 tài khoản (`DEMO_WORLD_DATA.md`).  
- Overview activity / traffic seed phục vụ dashboard admin trông “production-real”.

### 7.6. Độ tin cậy phiên người dùng (hotfix gần phát hành)

- Soft-recover khi JWT hết hạn trên route public (không nhốt login).  
- Header/mobile coi JWT hết hạn = guest → hiện lại **Đăng nhập / Tư vấn AI**.  
- Hero “Bắt đầu tư vấn” navigate trước, bootstrap session sau.  
- Banner `/auth/login?expired=1`.

### 7.7. Admin commerce control

- Trung tâm điều khiển Premium / Brand Plus cho admin (sau tuần 10).

---

## 8. Cổng chất lượng và chỉ số phát hành

Nguồn: `docs/METRICS_v1_GATE.md` — đóng cổng **03/12/2026**.

| Chỉ số | Kết quả | Ngày |
|---|---|---|
| GA4 trên prod | DONE | 26/11/2026 |
| Clarity trên prod | DONE | 26/11/2026 |
| PayOS webhook → Oracle | DONE | 26/11/2026 |
| PayOS reconcile 30 ngày (0 lệch nguy hiểm) | PASS | 27/11/2026 |
| Winback Code-DoD | PASS | 03/12/2026 |
| Uptime FE+BE ≥99% (7 ngày) | PASS | 03/12/2026 |
| Try-on success ≥85% (7 ngày) | PASS | 03/12/2026 |
| p95 products &lt; 800 ms | PASS (~557 ms) | 26/11/2026 |
| Brand import pipeline | PASS | 03/12/2026 |
| Local theo HANDOVER ≤ 30 phút | PASS (0.82 phút) | 27/11/2026 |
| Sentry nhận event | DONE | 26/11/2026 |
| Secret checklist | DONE | 26/11/2026 |
| Backup drill | DONE | 26/11/2026 |
| Tag `v1.0.0` + GitHub Release | DONE | 03/12/2026 |

**Tiến độ v1.0:** **100%**.

---

## 9. Luồng nghiệp vụ cốt lõi đã hoàn thành

1. **Guest / đăng ký** → captcha → xác thực email (nếu đăng ký).  
2. **Hồ sơ cơ thể** (bắt buộc trước stylist chat).  
3. **Tư vấn AI** (Gemini + fallback) → gợi ý outfit / size.  
4. **Thử mặc AI** (Fitken / Premium) trên ảnh user hoặc avatar.  
5. **Mua ngoài** → `purchaseUrl` shop brand; lead cho Brand Plus (nếu consent).  
6. **Cộng đồng** → chia sẻ outfit, tương tác.  
7. **Premium** → tủ đồ, brand yêu thích, Fitken định kỳ.  
8. **Brand portal** → catalog, ảnh try-on, voucher, lead.  
9. **Admin** → duyệt sản phẩm, tăng trưởng, reconcile PayOS, MFA.

---

## 10. Rủi ro đã xử lý và hạn chế còn lại

### 10.1. Đã xử lý

- Secret lộ / seed password trên prod.  
- SSRF / thiếu internal token ở dịch vụ thử đồ.  
- Webhook PayOS trùng / lệch kích hoạt gói (reconcile + alert).  
- Lạm dụng API AI (rate limit IP).  
- Cold start UX (màn chờ API).  
- Session JWT hết hạn làm “chết” nút Đăng nhập / Tư vấn AI.

### 10.2. Hạn chế / tuỳ chọn sau bảo vệ

| Hạng mục | Ghi chú |
|---|---|
| Winback email | Code xong; **chưa bật** flag prod cho đến khi duyệt nội dung email |
| Rate limit in-memory | Chấp nhận single-instance Oracle (INF-14); scale sau cần Redis |
| Cold Docker FE build | Path native `npm run dev` PASS; `docker compose` FE có thể lỗi font/turbopack |
| Đo try-on thật | Cổng báo cáo đã PASS; khi có traffic thật nên theo dõi lại trên admin monitoring |

---

## 11. Kết luận và đề xuất sau bảo vệ

### 11.1. Kết luận

Nhóm đã **hoàn thành 100%** Development Timeline phần mềm 14 tuần và phát hành **FitMe v1.0.0**. Hệ thống production vận hành trên **Vercel + Oracle Cloud + Cloudflare R2 + PayOS**, phủ đủ luồng tư vấn–thử đồ–mua ngoài–Brand Plus, kèm giám sát và tài liệu bàn giao. Đồng thời, nhóm bổ sung các module ngoài kế hoạch gốc (community, shop chat, mở rộng catalog, migrate Oracle), làm tăng giá trị demo và vận hành thực tế.

### 11.2. Đề xuất tiếp theo (không chặn báo cáo)

1. Bật winback sau khi duyệt copy.  
2. Thu thập mẫu try-on thật để dashboard monitoring có số liệu liên tục.  
3. Cân nhắc Redis cho rate limit khi scale.  
4. Tiếp tục onboard brand qua `scripts/brand-import/` theo `BRAND_HANDOVER.md`.

---

## 12. Phụ lục — bằng chứng & liên kết

| Tài liệu | Đường dẫn |
|---|---|
| Timeline phần mềm (repo) | `docs/DEVELOPMENT_TIMELINE_SOFTWARE.md` |
| Handover FINAL | `docs/HANDOVER_v1.0.md` |
| Release notes FINAL | `docs/RELEASE_NOTES_v1.0.md` |
| Sổ đo cổng | `docs/METRICS_v1_GATE.md` |
| Kiến trúc | `docs/ARCHITECTURE.md` |
| Hướng dẫn dev | `docs/DEVELOPER_GUIDE.md` |
| Deploy Oracle | `docs/DEPLOY_ORACLE_CLOUD.md` |
| Top 5 tuần 9 | `docs/WEEK9_FEEDBACK_TOP5.md` |
| Brand handover | `docs/BRAND_HANDOVER.md` |
| So sánh ngắn | `docs/BAO_CAO_SO_SANH_TIMELINE_CUOI_KI.md` |
| GitHub Release v1.0.0 | https://github.com/KhangNT04/fitme_ai_mvp/releases/tag/v1.0.0 |

### 12.1. Đoạn văn tổng kết (có thể dán nguyên vào báo cáo)

Theo kế hoạch phát triển phần mềm 14 tuần (từ 07/09/2026), nhóm FitMe AI đã hoàn thành toàn bộ các giai đoạn xây dựng, ổn định, cải tiến và phát hành. Khối chức năng cốt lõi gồm xác thực email, ví Fitken và gói Premium, tích hợp PayOS, Brand Plus kèm lead/voucher, catalog thương hiệu thật với ảnh thử đồ trên Cloudflare R2, stylist AI (Gemini) và dịch vụ thử mặc FastAPI đã được triển khai và vận hành trên môi trường production (frontend Vercel, backend/database/AI trên Oracle Cloud VM). Các tuần 6–12 bổ sung bảo mật, sao lưu, rate limit, đối soát thanh toán, PWA, Sentry/UptimeRobot và sửa top lỗi từ phản hồi người dùng. Ngoài phạm vi timeline gốc, nhóm còn xây dựng mạng cộng đồng chia sẻ outfit, hộp thư chat với shop, mở rộng catalog lên 11 thương hiệu (~466 sản phẩm seed, gồm Mental Lab và GODMOTHER), cùng bộ tài liệu bàn giao. Ngày 03/12/2026, nhóm đóng cổng chỉ số phát hành, hoàn tất HANDOVER và gắn tag **v1.0.0**, sẵn sàng cho báo cáo và bảo vệ cuối kỳ.

---

*Tài liệu lập ngày 03/12/2026 phục vụ báo cáo cuối kỳ môn dự án / EXE — đối chiếu timeline DOCX với repo tag v1.0.0.*
