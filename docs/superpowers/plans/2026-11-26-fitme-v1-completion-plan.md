# FitMe v1.0 — Kế hoạch thực thi (đặc tả 1.1)

> **Trạng thái:** ĐÃ DUYỆT — 2026-11-26 · Code-DoD + Ops P0 + **A0 GA/Clarity DONE** → `v1.0-rc` eligible sau verify.
> **Đặc tả:** [1.1](../specs/2026-11-26-fitme-v1-completion-design.md).
> **Phạm vi:** đủ timeline · **Thứ tự:** P0→P1→P2 · **Cổng:** Code-DoD / Ops-DoD · **Tag:** `v1.0-rc` rồi `v1.0.0`.
> **Effort:** A 10–14h · B 12–16h · C 16–22h · D 10–14h · **Tổng 48–72h**.

Mỗi bước: `[C]` = Code-DoD · `[O]` = Ops-DoD.

---

## Sprint A — P0 · verify + giám sát + AI cost + backup (10–14h)

### A0. Smoke tuần 4 trên stack hiện tại `(4)` · P0

- [x] `[O]` GA4: Measurement ID `G-BLG4C9HNW6` trên Vercel Production (2026-11-26); Realtime sau redeploy
- [x] `[O]` Clarity: Project ID `zjry0umcgk` trên Vercel Production (2026-11-26)
- [x] `[C]`/`[O]` PayOS: webhook kênh 12928 → Oracle sslip.io (2026-11-26)
- [x] Cập nhật ma trận: tuần 4 → **DONE** (PayOS + GA/Clarity) — `METRICS_v1_GATE.md`
- [x] Kết quả A0 ghi `docs/METRICS_v1_GATE.md`
- [x] **Kiểm tra:** không giả định “DONE từ tuần 10”

### A1. Sentry BE `(12.1)` · P0

- [x] `[C]` Dependency + `SENTRY_DSN` + scrub PII
- [x] `[O]` DSN trên `.env.oracle`; gửi 1 event thử
- [x] **Xong khi:** event trên Sentry project BE

### A2. Sentry FE `(12.1)` · P0

- [x] `[C]` `@sentry/react` + `@sentry/node` (tránh Edge Node imports); build OK không DSN
- [x] `[O]` `NEXT_PUBLIC_SENTRY_DSN` Vercel; Production Ready `110241c`/`dca485a`
- [x] **Xong khi:** event FE hiện Sentry

### A3. Sentry VTON `(12.1)` · P0

- [x] `[C]` `sentry-sdk` + env
- [x] `[O]` DSN trên VM; capture thử
- [x] **Xong khi:** event VTON hiện

### A4. Health VTON + UptimeRobot `(12.1)(8.3)` · P0

- [x] `[C]` HealthIndicator → ai-vton nội bộ
- [x] `[O]` UptimeRobot FE + BE health Up
- [x] **Xong khi:** monitor Up (dừng ai-vton → health đổi: ops verify khi cần)
- [x] **Kiểm tra:** không public :8001

### A5. pytest VTON CI `(12.2c)` · P0

- [x] `[C]` Job CI + `test-all.sh`
- [x] **Xong khi:** CI xanh có pytest

### A6. `VTON_MAX_JOBS` + sanitize `(12.2a)(12.2b)` · P0

- [x] `[C]` Cap + BUSY; map tiếng Việt; test
- [x] **Xong khi:** pytest + BE/FE không lộ stack

### A7. Rate limit IP `(8.1)` · P0

- [x] `[C]` Login, captcha, session, chat, try-on; 429; test SEC-ABU
- [x] Cập nhật `12-security.md`, `KNOWN_ISSUES` INF-14
- [x] **Xong khi:** test 429; E2E ổn (`dca485a` rate-limit bump cho CI)

### A8. Backup/restore Oracle `(6.2)` · P0

- [x] `[C]` `docs/BACKUP_RESTORE_ORACLE_POSTGRES.md` + phụ lục Neon/Render
- [x] `[O]` **Drill 1 lần** → `Drill đã chạy: 2026-11-26`
- [x] Link `DEPLOY_ORACLE_CLOUD.md`
- [x] **Xong khi:** ngày drill có trong doc

### A9. Secret rotation checklist `(6.1)` · P0

- [x] `[C]` `docs/SECRET_ROTATION_CHECKLIST.md`
- [x] `[O]` Tick mục bắt buộc (không `FITME_SEED_PASSWORD` prod; JWT đồng bộ)
- [x] **Xong khi:** checklist có ngày xác nhận 2026-11-26

### A10. Cổng Sprint A

- [x] Code-DoD A1–A9
- [x] Ops: Sentry DSN + Uptime Up + A0 GA/Clarity IDs trên Vercel (2026-11-26)
- [x] Smoke health sau deploy (API UP; FE 200)
- [x] **Xong khi:** cổng §3b “Ra khỏi Sprint A” — A0 DONE

---

## Sprint B — P0 tiền + P1 dữ liệu/UX (12–16h)

### B1. PayOS reconcile `(10.1)` · P0

- [x] `[C]` Service + `GET /admin/billing/reconcile` + FE trang; Premium **và** Brand Plus; test mock
- [x] `API_CONTRACT.md`
- [x] **Xong khi:** admin thấy lệch; test xanh

### B2. Alert PENDING > 30p `(10.2)` · P0

- [x] `[C]` Job: warn + Sentry + **email admin**; test 31p/10p
- [ ] `[O]` Xác nhận email admin nhận được 1 cảnh báo thử (hoặc log sink test) — tùy traffic PENDING
- [x] **Xong khi:** Code-DoD alert (Ops email thử còn tùy)

### B3. Expire/renew tests `(10.2)` · P0

- [x] `[C]` Test Premium `expireSubscriptions` + Brand Plus hiện có
- [x] **Xong khi:** đủ bằng chứng test

### B4. Indexes `(8.2)` · P1

- [x] `[C]` Migration V46+
- [x] `[O]` Backup A8 trước apply prod; Flyway V47 trên Oracle
- [x] **Xong khi:** index trên prod

### B5. Winback + unsubscribe `(11.1)` · P1

- [x] `[C]` Migration, job ≥7 ngày, template, unsubscribe, test
- [x] `[C]` `fitme.winback.enabled` **default false**
- [ ] `[O]` Chỉ bật prod sau OK copy (bạn) — **cố ý off**
- [x] **Xong khi:** Code-DoD; Ops khi bật flag

### B6. Màn chờ API `(8.3)` · P1

- [x] `[C]` UI chờ + retry khi 502/503/timeout; test
- [x] **Xong khi:** giả 503 → chờ → recovery

### B7. Cổng Sprint B

- [x] Deploy sau backup; mở reconcile
- [x] Không P0 thanh toán mới
- [x] **Xong khi:** B1–B6 Code-DoD

---

## Sprint C — P1 Top5 rồi P2 (16–22h)

### C1. Top 5 surface hiện tại `(9.1)` · P1

- [x] Đề xuất 5 (discover/try-on/community/portal/auth) → chốt trong `WEEK9_FEEDBACK_TOP5.md`
- [x] `[C]` Sửa + test từng cái; `WEEK9_FEEDBACK_TOP5.md`
- [x] **Xong khi:** 5/5

### C2. Brand handover 1 trang `(7.1)` · P2

- [x] `[C]` `docs/BRAND_HANDOVER.md`
- [x] **Xong khi:** ops làm theo không hỏi

### C3. Brand import pipeline `(7.2)` · P2

- [x] `[C]` Script **CSV/JSON → catalog → try-on checklist → R2**
- [ ] `[O]` Nếu scrape: dòng trong `BRAND_SOURCE_APPROVALS.md` trước
- [x] Đo script validate ~1s; METRICS ghi OK (script); brand thật ≤30p còn ops
- [x] **Xong khi:** Code-DoD pipeline

### C4. PWA/TWA `(9.2)` · P2

- [x] `[C]` Manifest + SW installable; docs TWA; USER_GUIDE
- [x] **Xong khi:** Chrome Install app; CI build OK

### C5. Cổng Sprint C

- [x] Deploy; smoke community + PWA; đọc brand runbook
- [x] **Xong khi:** C1–C4 Code-DoD

---

## Sprint D — Freeze, đo, rc → v1.0.0 (10–14h)

### D1. Feature freeze `(13.1)` · P1

- [x] Chỉ hotfix + docs; không feature community/catalog/portal mới (ops track)

### D2. Full test + hồi quy hướng hiện tại `(13.1)` · P1

- [x] `[C]` mvn / npm test / build / Playwright / pytest — CI `dca485a` xanh (E2E 131)
- [ ] `[O]` Hồi quy prod đầy đủ (login → … → admin MFA) — ops manual khi cần
- [x] **Xong khi:** CI xanh

### D3. Docs `(13.2)` · P1

- [x] `[C]` README Brand Plus+community; API/DEV/ARCH; handover/metrics/status cập nhật
- [x] **Xong khi:** review diff docs

### D4. Perf smoke + sổ đo `(8` chỉ số`)` · P1

- [x] `[O]` `docs/PERF_SMOKE_v1.md` (p95 ≈ 557ms PASS)
- [x] `[O]` Điền `docs/METRICS_v1_GATE.md` (§7b — A0 DONE)
- [x] **Xong khi:** A0 GA/Clarity DONE (ô §7b còn lại không chặn `v1.0-rc`)

### D5. Tag `v1.0-rc` `(14` một phần`)`

- [x] Điều kiện: P0+P1 Code-DoD + Ops-DoD P0 + **A0 GA/Clarity DONE** (2026-11-26)
- [x] RELEASE_NOTES cập nhật A0 DONE / `v1.0.0` còn chờ handover
- [x] **Xong khi:** tag `v1.0-rc` trên git (verify prod: gtag `G-BLG4C9HNW6` + Clarity `zjry0umcgk`)

### D6. Tag `v1.0.0` + handover `(14.*)`

- [x] P2 Code-DoD (C2–C4); METRICS: handover + reconcile PASS; winback N/A; **còn** uptime/try-on 7d
- [x] `[C]` `HANDOVER_v1.0.md` + RELEASE_NOTES (DRAFT — FINAL khi tag)
- [x] `[O]` Thử local theo HANDOVER ≤ 30 phút — **PASS 2026-11-27, 0.82 phút** (ghi `METRICS_v1_GATE.md` / `HANDOVER_v1.0.md`)
- [ ] Tag `v1.0.0` + GitHub Release — **chặn** bởi §7b uptime 7d + try-on (đủ cửa sổ ≈ 2026-12-03; 0 mẫu try-on hiện tại)
- [ ] **Xong khi:** cổng §3b `v1.0.0`

---

## Nhật ký duyệt (đặc tả 1.1)

| # | Mặc định | Xác nhận |
|---|---|---|
| 1 | Trượt ngày; rc rồi v1.0.0 | |
| 2 | Winback flag off | |
| 3 | Giữ sslip.io | |
| 4 | Bạn chạy drill/secret trên VM | |
| 5 | Builder đề xuất Top5 | |
| 6 | Brand = CSV/JSON; scrape cần approval | |

**Chốt đặc tả 1.1:** ☑ OK mặc định (2026-11-26)

```
User: "OK hãy thực hiện đến khi hoàn thành tất cả"
```

---

## Phụ lục — Commit gợi ý

1. `test+docs: week4 prod smoke gate (A0)`
2. `ci(vton)+feat(vton): pytest, job cap, sanitize`
3. `feat(observability): Sentry + VTON health indicator`
4. `feat(security): IP rate limits`
5. `docs(ops): backup/restore + secret checklist`
6. `feat(admin): PayOS reconcile Premium+Brand Plus`
7. `feat(billing): PENDING>30m alerts`
8. `perf(db): load indexes`
9. `feat(retention): winback + unsubscribe (flagged off)`
10. `feat(ui): API waking wait screen`
11. `fix+docs: week9 top5 (current surfaces)`
12. `feat(scripts): brand CSV/JSON import pipeline`
13. `docs: brand handover one-pager`
14. `feat(pwa): manifest + SW + TWA notes`
15. `docs: metrics gate + perf smoke + handover`
16. `chore(release): tag v1.0-rc`
17. `chore(release): tag v1.0.0`
