# FitMe v1.0 — Đặc tả hoàn thành (lộ trình gốc × phiên bản hiện tại)

> **Trạng thái:** ĐÃ DUYỆT (OK mặc định) — 2026-11-26 · đang thi công theo plan 1.1.
> **Phiên bản đặc tả:** **1.1** (nâng cấp sau design review → mục tiêu chất lượng đặc tả **≥ 9.5/10**)
> **Ngày:** 2026-11-26 · **Baseline code:** `main@bf0d422`
> **Lộ trình gốc:** `FitMe_Development_Timeline_Software.docx` ≡ [`docs/DEVELOPMENT_TIMELINE_SOFTWARE.md`](../../DEVELOPMENT_TIMELINE_SOFTWARE.md)
> **Kế hoạch thi công:** [`../plans/2026-11-26-fitme-v1-completion-plan.md`](../plans/2026-11-26-fitme-v1-completion-plan.md)
> **Nguyên tắc:** (1) không bỏ rơi tuần 1–14 · (2) thứ tự theo hướng prod · (3) ghép phần đã ship ngoài timeline · (4) **Code-DoD ≠ Ops-DoD** · (5) **mọi chỉ số gốc đều đo được**.

### Changelog 1.0 → 1.1 (đóng gap review)

| Gap review | Cách đóng trong 1.1 |
|---|---|
| Ước lượng lạc quan | Effort **48–72h**; Sprint C buffer 16–22h |
| P0 phụ thuộc ops | Tách **Code-DoD** / **Ops-DoD**; cổng ra tag rõ |
| Chỉ số docx chưa operationalize | §7b sổ đo: ai / lệnh / cửa sổ / pass-fail |
| Tuần 1–5 DONE hơi mạnh | Tuần 4 = **PENDING-VERIFY**; bước A0 smoke bắt buộc |
| Scrape mơ hồ pháp lý | §5.4: **mặc định CSV/JSON**; scrape chỉ khi brand cho phép |
| Acceptance lệch plan | §7 đủ B6, C2, cổng rc/v1.0 |
| Áp lực 13/12 vs P2 | **`v1.0-rc`** khi P0+P1 Code+Ops; **`v1.0.0`** khi thêm P2 |

---

## 1. Intent

Hoàn thành **đủ** Development Timeline 14 tuần trên nền **sản phẩm đang chạy thật**, rồi phát hành có kiểm soát (`v1.0-rc` → `v1.0.0`).

| Lớp | Vai trò |
|---|---|
| **Lộ trình gốc** | Danh sách việc + chỉ số — không cắt |
| **Hướng dự án hiện tại** | Thứ tự và cách làm — bảo vệ prod đang dùng |
| **Cổng phát hành** | Phân tách hoàn thành kỹ thuật (code) và hoàn thành vận hành (ops) |

**Hướng hiện tại:**

| Trục | Thực tế prod |
|---|---|
| Stack | Vercel + Oracle always-on + Postgres VM + R2 + PayOS (Render = backup) |
| Kiếm tiền | Premium + Brand Plus |
| AI / chi phí | Gemini + FASHN (+ FASHN credit monitor) |
| Surface | Discover · try-on · community/shop chat · portal 2FA |
| Demo | Demo world · catalog XIII–HOWS |

## 2. Mục tiêu / Phi mục tiêu / Phản mục tiêu

### Mục tiêu

1. Ma trận §4 → **100% DONE** (sau verify tuần 4).
2. Community / Oracle / 2FA / demo nằm trong docs + hồi quy bàn giao.
3. **`v1.0-rc`** khi P0+P1 đạt Code-DoD **và** Ops-DoD tối thiểu; **`v1.0.0`** khi thêm P2 + sổ đo §7b pass + handover ≤ 30 phút local.

### Phi mục tiêu

- Marketing / liên hệ brand (`DEVELOPMENT_TIMELINE.md`).
- Đưa lại in-app cart; Redis cluster / multi-region (INF-14 ghi nợ nếu còn 1 instance).
- Feature community/portal **mới** sau freeze.

### Phản mục tiêu

- Đổi định nghĩa thành công để “xong sớm”.
- Cắt PWA / brand pipeline / cold-start / backup drill vì trễ.
- Gắn `v1.0.0` khi còn MISSING/PARTIAL hoặc Ops-DoD P0 chưa đạt.
- Commit secret; README còn mô tả giỏ hàng in-app.

## 3. Ràng buộc

| Ràng buộc | Chi tiết |
|---|---|
| Phạm vi | Toàn bộ Tuần 1–14 phần mềm |
| Stack | Oracle Postgres primary; tài liệu cập nhật khỏi Neon/Render-as-primary |
| CI | BE + FE + E2E + pytest VTON → deploy → hồi quy |
| Lịch | Mục tiêu quanh 13/12; **trượt ngày OK**; không cắt. `v1.0-rc` có thể trước `v1.0.0` |
| Effort | **48–72 giờ** tổng (không còn 34–44); có thể >6h/tuần khi bắt kịp |

## 3b. Definition of Done — Code vs Ops

Mọi hạng mục P0/P1 có hai lớp. **Không** gọi là xong tuần chỉ vì PR merge.

| Lớp | Định nghĩa | Ví dụ |
|---|---|---|
| **Code-DoD** | Merged `main`, CI xanh, feature flag an toàn, test tự động theo plan | Sentry SDK có mặt; rate limit 429 có test; trang reconcile có test mock |
| **Ops-DoD** | Cấu hình prod/thủ công hoàn tất + bằng chứng ghi ngày trong docs/HANDOVER | DSN Sentry trên Vercel+`.env.oracle`; UptimeRobot Up; `Drill đã chạy: YYYY-MM-DD`; secret checklist tick |

| Cổng | Điều kiện |
|---|---|
| **Ra khỏi Sprint A** | Code-DoD A1–A9; Ops-DoD: DSN (hoặc ghi “chưa — blocker tag”) + Uptime FE/BE hoặc ticket mở rõ chủ sở hữu |
| **`v1.0-rc`** | P0+P1 Code-DoD; Ops-DoD P0: Sentry nhận event thật, Uptime 2 monitor Up, backup drill có ngày, secret checklist ≥ mục bắt buộc; tuần 4 verified |
| **`v1.0.0`** | Thêm P2 Code+Ops (PWA installable + brand pipeline đo ≤30p); §7b sổ đo pass; HANDOVER thử ≤30p |

## 4. Ma trận lộ trình gốc × phiên bản hiện tại

- **DONE** — đạt ý nghĩa tuần gốc trên bản hiện tại.
- **PENDING-VERIFY** — từng DONE theo audit cũ; **phải smoke lại** trước khi giữ DONE.
- **PARTIAL** / **MISSING** — còn việc trong plan.
- **N/A** — tuần planning.

### 4.1 Tuần 1–5

| Tuần | Hạng mục | TT | Ghi chú 1.1 |
|---|---|---|---|
| 1 | Deploy gap, captcha, CI | DONE | Giữ |
| 2 | Planning | DONE | Giữ |
| 3 | Email HTTPS | DONE | Giữ |
| 4 | Fitken, PayOS, growth, **GA4/Clarity**, admin | **PENDING-VERIFY** | Bước **A0**: smoke GA4/Clarity hit + PayOS webhook path trên stack Oracle; fail → PARTIAL + việc sửa |
| 5 | Brand Plus, catalog, try-on image | DONE | 9 brand / 421 SP — giữ; không thay A0 |

### 4.2–4.9 Tuần 6–14 (tóm tắt trạng thái — chi tiết việc ở plan)

| # | Hạng mục | TT | Bậc |
|---|---|---|---|
| 6.1 | Secret rotation + xác nhận prod | PARTIAL | P0 |
| 6.2 | Backup/restore (+ phụ lục Neon/Render) | PARTIAL | P0 |
| 6.3a–d | Preview / Session / refresh / hydration | DONE | — |
| 7.1 | Handover + hướng dẫn 1 trang | PARTIAL | P2 |
| 7.2 | Pipeline import/scrape + try-on eval | MISSING | P2 |
| 7.3 | Re-review + chặn URL | DONE | — |
| 8.1 | Rate limit IP | MISSING | P0 |
| 8.2 | Indexes | MISSING | P1 |
| 8.3 | Cold-start: uptime + màn chờ FE | PARTIAL | P0/P1 |
| 9.1 | Top 5 + test | PARTIAL | P1 |
| 9.2 | PWA/TWA | MISSING | P2 |
| 10.1 | PayOS reconcile Premium+Brand Plus | PARTIAL | P0 |
| 10.2 | Alert >30p + expire/renew | PARTIAL | P0 |
| 11.1 | Winback + unsubscribe | MISSING | P1 |
| 11.2 | FAVORITES_ONLY | DONE | — |
| 12.1 | Sentry + Uptime (VTON qua BE health) | PARTIAL | P0 |
| 12.2a–c | VTON cap / sanitize / pytest CI | MISSING/PARTIAL | P0 |
| 13.* | Freeze + full test + docs | MISSING/PARTIAL | P1 |
| 14.* | Tag + handover | MISSING/PARTIAL | P1 |

### 4.10 Ngoài timeline (giữ trong bàn giao + hồi quy)

Community, shop chat, admin 2FA/audit, FASHN credit monitor, Oracle/Caddy/Postgres VM, demo world, portal nav — **không xoá**; có mặt trong ARCHITECTURE, HANDOVER, hồi quy D2.

## 5. Quyết định kỹ thuật

### 5.1 Giám sát `(12)(8.3)`

- Sentry FE/BE/VTON; DSN env; không PII.
- UptimeRobot: FE + `/actuator/health`.
- HealthIndicator probe `ai-vton:8001` nội bộ — **không** public `/vton`.
- **Ops-DoD:** event thử thật trên Sentry + 2 monitor Up (ghi HANDOVER).

### 5.2 Rate limit IP `(8.1)`

| Nhóm | Limit đề xuất | Cửa sổ |
|---|---|---|
| Login / MFA | 30 / IP | 15 phút |
| Captcha | 20 / IP | 15 phút |
| Tạo session | 60 / IP | 15 phút |
| Chat send | 40 / IP | 1 giờ |
| Try-on generate | 20 / IP | 1 giờ |

In-memory; tin `X-Forwarded-For` chỉ từ Caddy; INF-14 cập nhật. Builder ±50% nếu E2E flaky.

### 5.3 Backup `(6.2)`

- Primary: `BACKUP_RESTORE_ORACLE_POSTGRES.md` + **1 drill có ngày**.
- Phụ lục Neon/Render failover.
- **Ops-DoD:** dòng `Drill đã chạy: YYYY-MM-DD` (blocker `v1.0-rc` nếu thiếu).

### 5.4 Brand pipeline `(7.2)` — **an toàn trước, scrape có điều kiện**

**Thứ tự bắt buộc:**

1. **Mặc định:** import **CSV/JSON** do brand/ops cung cấp (hoặc export từ nguồn chính thức được phép) → validate schema → merge `fashion-catalog.json` / API import.
2. Checklist chọn ảnh try-on + mirror R2 + handover credentials.
3. **Scrape tự động chỉ khi:** có xác nhận bằng văn bản/email brand (hoặc nguồn ToS cho phép) — lưu bằng chứng trong `docs/BRAND_SOURCE_APPROVALS.md` (không secret). Không có xác nhận → **không scrape**.

Tiêu chí gốc giữ: ≤ 30 phút / brand; 100% ảnh R2; 100% link mua hợp lệ; không ghi đè edit brand đã duyệt.

### 5.5 PWA/TWA `(9.2)`

- Manifest + icons + SW installable; docs TWA/PWABuilder; USER_GUIDE cài app.
- Code-DoD: Install app trên Chrome; build CI xanh.
- Ops-DoD: đoạn HANDOVER + (tuỳ chọn) APK thử nội bộ.

### 5.6 Cold-start UX `(8.3)`

- FE màn chờ + retry khi 502/503/timeout bootstrap.
- Cùng UI phủ Render wake khi failover.

### 5.7 PayOS / winback / index / VTON

- Reconcile admin Premium + Brand Plus.
- Alert PENDING > 30p: **log.warn + Sentry + email admin** (bắt buộc).
- Winback: inactive ≥ 7 ngày, cửa sổ 30 ngày, unsubscribe; **`fitme.winback.enabled` default false** đến khi OK copy.
- Indexes V46+; `VTON_MAX_JOBS`; sanitize + pytest CI.

### 5.8 Top 5 `(9.1)`

Surface: Discover · try-on · community/shop · portal · auth. File `WEEK9_FEEDBACK_TOP5.md`. Builder đề xuất → bạn chốt → sửa + test.

### 5.9 Docs `(13)(14)`

Brand Plus + community + Oracle; gỡ cart README; HANDOVER đủ env tên, monitoring, PWA, brand pipeline, MFA.

### 5.10 Hiệu năng tuần 8 (chỉ số gốc)

Trước `v1.0-rc`: đo p95 `GET /api/v1/products?limitPerBrand=10` và `/actuator/health` khi BE nóng (sau warmup), N≥50 request — ghi `docs/PERF_SMOKE_v1.md`. Mục tiêu **p95 &lt; 800 ms** (ý timeline). Fail → mở issue P1, không chặn rc nếu đã document + có kế hoạch; **chặn v1.0.0** nếu p95 &gt; 2s hoặc 5xx &gt; 1% trong mẫu.

## 6. Ưu tiên + sprint hành

### 6.1 Bậc

| Bậc | Hạng mục |
|---|---|
| **P0** | A0 verify W4 · PayOS reconcile+alert · rate limit · backup+secret · Sentry/Uptime/VTON health · VTON cap+pytest |
| **P1** | Indexes · màn chờ API · winback · Top5 · freeze/test/docs/handover · perf smoke |
| **P2** | Brand import pipeline · handover 1-pager · PWA/TWA |

Quy tắc: chưa xong P0 Code-DoD → không P2. `v1.0.0` chỉ khi P0+P1+P2 + sổ đo.

### 6.2 Sprint + effort 1.1

| Sprint | Nội dung | Effort |
|---|---|---|
| **A** | A0 + P0 giám sát/AI/backup | **10–14h** code + ops song song |
| **B** | P0 tiền + P1 index/winback/waiting | **12–16h** |
| **C** | P1 Top5 rồi P2 brand+PWA | **16–22h** |
| **D** | Freeze, test, docs, rc→tag, handover | **10–14h** |
| **Tổng** | | **48–72h** |

Chi tiết checkbox: **plan**.

## 7. Tiêu chí chấp nhận (đủ plan)

| ID | Hạng mục | Pass |
|---|---|---|
| A0 | Tuần 4 verify | GA4/Clarity có hit; PayOS path OK trên Oracle → tuần 4 DONE |
| A1 | Sentry 3 lớp | Event thử FE/BE/VTON (**Ops**) |
| A2 | Uptime + VTON health | 2 monitor Up; tắt ai-vton → health phản ánh |
| A3 | pytest CI | Job xanh |
| A4 | Rate limit IP | Test 429; E2E không flaky |
| A5 | Backup drill | Ngày trong runbook (**Ops**) |
| A6 | Secret checklist | Mục bắt buộc tick (**Ops**) |
| B1 | Reconcile | Premium + Brand Plus; test mock |
| B2 | Alert 30p | WARN+Sentry+email; test đồng hồ |
| B3 | Expire/renew | Test Premium+Brand Plus |
| B4 | Indexes | V46+ trên prod sau backup |
| B5 | Winback | Test + unsubscribe; flag theo §9 |
| B6 | Màn chờ API | Giả 503 → UI chờ → recovery |
| C1 | Top5 | 5/5 + file + test |
| C2 | Brand handover doc | Ops làm theo không hỏi |
| C3 | Brand pipeline | ≤30p; R2; link; có approval nếu scrape |
| C4 | PWA/TWA | Installable + docs |
| D1 | Freeze + full test + community hồi quy | CI + checklist prod |
| D2 | Docs | README/API/ARCH/timeline khớp |
| R1 | Tag `v1.0-rc` | Cổng §3b |
| R2 | Tag `v1.0.0` | Cổng §3b + §7b |

## 7b. Sổ đo chỉ số gốc (operationalize)

File kết quả: `docs/METRICS_v1_GATE.md` (điền trước `v1.0.0`).

| Chỉ số (docx) | Cách đo | Pass | Ai | Cửa sổ |
|---|---|---|---|---|
| Đơn PayOS khớp DB | Chạy reconcile admin `days=30`; 0 lệch loại “PayOS PAID / DB chưa kích hoạt” | 100% không lệch nguy hiểm | Ops+dev | Trước v1.0.0 |
| Email nhắc ≥95% | Log job winback: sent/(sent+failed); bật flag trên mẫu nhỏ trước | ≥95% hoặc 0 fail trên mẫu ≥20 | Dev | Khi bật flag |
| Uptime ≥99% | UptimeRobot 7 ngày FE+BE | Cả hai ≥99% hoặc giải thích downtime đã biết | Ops | 7 ngày trước v1.0.0 |
| Try-on thành công ≥85% | SQL/admin: success/(success+fail) 7 ngày | ≥85% hoặc ghi chú quota FASHN | Dev | 7 ngày trước v1.0.0 |
| p95 API &lt; 800ms | `PERF_SMOKE_v1.md` | Theo §5.10 | Dev | Trước rc / siết ở v1.0.0 |
| Brand ≤30p | Đồng hồ wall-clock 1 lần thêm brand theo runbook | ≤30p | Ops/dev | Trước v1.0.0 |
| Local ≤30p | Người mới / máy sạch theo HANDOVER | ≤30p | Reviewer | Trước v1.0.0 |

## 8. Builder tự quyết

- Tên class, copy UI, cấu trúc test.
- Thư viện PWA (Serwist / next-pwa / tay).
- Rate limit ±50% trong bảng §5.2 nếu flaky.
- Job `@Scheduled` mới hay gộp billing — miễn đạt B2.
- **Không** tự ý scrape khi chưa có dòng trong `BRAND_SOURCE_APPROVALS.md`.

## 9. Bạn chốt (mặc định hướng hiện tại)

| # | Câu hỏi | Mặc định 1.1 |
|---|---|---|
| 1 | Lịch | Trượt ngày OK; **`v1.0-rc` rồi `v1.0.0`** |
| 2 | Winback | Flag **off** đến OK copy |
| 3 | Domain | Giữ **sslip.io** |
| 4 | Ops VM | Bạn chạy drill/secret (checklist sẵn) |
| 5 | Top5 | Builder đề xuất → bạn chốt |
| 6 | Brand nguồn | **CSV/JSON mặc định**; scrape chỉ khi có approval |

Trả lời **OK mặc định** = chốt đặc tả 1.1 và được phép thi công theo plan.

## 10. Liên kết

| Tài liệu | Vai trò |
|---|---|
| [`../plans/2026-11-26-fitme-v1-completion-plan.md`](../plans/2026-11-26-fitme-v1-completion-plan.md) | Checklist + cổng Code/Ops |
| [`../../DEVELOPMENT_TIMELINE_SOFTWARE.md`](../../DEVELOPMENT_TIMELINE_SOFTWARE.md) | Lộ trình gốc |
| [`../../DEPLOY_ORACLE_CLOUD.md`](../../DEPLOY_ORACLE_CLOUD.md) | Stack hiện tại |
| Design review canvas | Điểm xuất phát nâng cấp 1.1 |
