# FitMe v1.0 — Kế hoạch thực thi (đặc tả 1.1)

> **Trạng thái:** ĐÃ DUYỆT (OK mặc định) — 2026-11-26 · đang thi công.
> **Đặc tả:** [1.1](../specs/2026-11-26-fitme-v1-completion-design.md).
> **Phạm vi:** đủ timeline · **Thứ tự:** P0→P1→P2 · **Cổng:** Code-DoD / Ops-DoD · **Tag:** `v1.0-rc` rồi `v1.0.0`.
> **Effort:** A 10–14h · B 12–16h · C 16–22h · D 10–14h · **Tổng 48–72h**.

Mỗi bước: `[C]` = Code-DoD · `[O]` = Ops-DoD.

---

## Sprint A — P0 · verify + giám sát + AI cost + backup (10–14h)

### A0. Smoke tuần 4 trên stack hiện tại `(4)` · P0

- [ ] `[O]` GA4: mở prod, xác nhận hit Realtime / DebugView (hoặc tương đương)
- [ ] `[O]` Clarity: session mới xuất hiện (hoặc ghi URL project)
- [ ] `[C]/`[O]` PayOS: xác nhận webhook endpoint trỏ Oracle; 1 đơn test/sandbox hoặc đối chiếu log webhook gần nhất
- [ ] Cập nhật ma trận: tuần 4 → DONE hoặc PARTIAL + ticket
- [ ] **Xong khi:** kết quả ghi `docs/METRICS_v1_GATE.md` mục A0
- [ ] **Kiểm tra:** không giả định “DONE từ tuần 10”

### A1. Sentry BE `(12.1)` · P0

- [ ] `[C]` Dependency + `SENTRY_DSN` + scrub PII
- [ ] `[O]` DSN trên `.env.oracle`; gửi 1 event thử
- [ ] **Xong khi:** event trên Sentry project BE

### A2. Sentry FE `(12.1)` · P0

- [ ] `[C]` `@sentry/nextjs`; build OK không DSN
- [ ] `[O]` `NEXT_PUBLIC_SENTRY_DSN` Vercel; event thử browser
- [ ] **Xong khi:** event FE hiện Sentry

### A3. Sentry VTON `(12.1)` · P0

- [ ] `[C]` `sentry-sdk` + env
- [ ] `[O]` DSN trên VM; capture thử
- [ ] **Xong khi:** event VTON hiện

### A4. Health VTON + UptimeRobot `(12.1)(8.3)` · P0

- [ ] `[C]` HealthIndicator → ai-vton nội bộ
- [ ] `[O]` UptimeRobot FE + BE health Up
- [ ] **Xong khi:** dừng ai-vton → health đổi; monitor Up
- [ ] **Kiểm tra:** không public :8001

### A5. pytest VTON CI `(12.2c)` · P0

- [ ] `[C]` Job CI + `test-all.sh`
- [ ] **Xong khi:** CI xanh có pytest

### A6. `VTON_MAX_JOBS` + sanitize `(12.2a)(12.2b)` · P0

- [ ] `[C]` Cap + BUSY; map tiếng Việt; test
- [ ] **Xong khi:** pytest + BE/FE không lộ stack

### A7. Rate limit IP `(8.1)` · P0

- [ ] `[C]` Login, captcha, session, chat, try-on; 429; test SEC-ABU
- [ ] Cập nhật `12-security.md`, `KNOWN_ISSUES` INF-14
- [ ] **Xong khi:** test 429; E2E ổn (chỉnh ±50% nếu flaky)

### A8. Backup/restore Oracle `(6.2)` · P0

- [ ] `[C]` `docs/BACKUP_RESTORE_ORACLE_POSTGRES.md` + phụ lục Neon/Render
- [ ] `[O]` **Drill 1 lần** → `Drill đã chạy: YYYY-MM-DD`
- [ ] Link `DEPLOY_ORACLE_CLOUD.md`
- [ ] **Xong khi:** ngày drill có trong doc (**blocker rc nếu thiếu**)

### A9. Secret rotation checklist `(6.1)` · P0

- [ ] `[C]` `docs/SECRET_ROTATION_CHECKLIST.md`
- [ ] `[O]` Tick mục bắt buộc (ít nhất: không `FITME_SEED_PASSWORD` prod; JWT đồng bộ)
- [ ] **Xong khi:** checklist có ngày xác nhận

### A10. Cổng Sprint A

- [ ] Code-DoD A1–A9
- [ ] Ops: Sentry DSN hoặc ghi blocker; Uptime hoặc chủ sở hữu + hạn
- [ ] Smoke discover/login/health sau deploy
- [ ] **Xong khi:** cổng §3b “Ra khỏi Sprint A”

---

## Sprint B — P0 tiền + P1 dữ liệu/UX (12–16h)

### B1. PayOS reconcile `(10.1)` · P0

- [ ] `[C]` Service + `GET /admin/billing/reconcile` + FE trang; Premium **và** Brand Plus; test mock
- [ ] `API_CONTRACT.md`
- [ ] **Xong khi:** admin thấy lệch; test xanh

### B2. Alert PENDING > 30p `(10.2)` · P0

- [ ] `[C]` Job: warn + Sentry + **email admin**; test 31p/10p
- [ ] `[O]` Xác nhận email admin nhận được 1 cảnh báo thử (hoặc log sink test)
- [ ] **Xong khi:** Code+Ops alert

### B3. Expire/renew tests `(10.2)` · P0

- [ ] `[C]` Test Premium `expireSubscriptions` + Brand Plus hiện có
- [ ] **Xong khi:** đủ bằng chứng test

### B4. Indexes `(8.2)` · P1

- [ ] `[C]` Migration V46+
- [ ] `[O]` Backup A8 trước apply prod
- [ ] **Xong khi:** index trên prod

### B5. Winback + unsubscribe `(11.1)` · P1

- [ ] `[C]` Migration, job ≥7 ngày, template, unsubscribe, test
- [ ] `[C]` `fitme.winback.enabled` **default false**
- [ ] `[O]` Chỉ bật prod sau OK copy (bạn)
- [ ] **Xong khi:** Code-DoD; Ops khi bật flag

### B6. Màn chờ API `(8.3)` · P1

- [ ] `[C]` UI chờ + retry khi 502/503/timeout; test
- [ ] **Xong khi:** giả 503 → chờ → recovery

### B7. Cổng Sprint B

- [ ] Deploy sau backup; mở reconcile
- [ ] Không P0 thanh toán mới
- [ ] **Xong khi:** B1–B6 Code-DoD

---

## Sprint C — P1 Top5 rồi P2 (16–22h)

### C1. Top 5 surface hiện tại `(9.1)` · P1

- [ ] Đề xuất 5 (discover/try-on/community/portal/auth) → **bạn chốt**
- [ ] `[C]` Sửa + test từng cái; `WEEK9_FEEDBACK_TOP5.md`
- [ ] **Xong khi:** 5/5

### C2. Brand handover 1 trang `(7.1)` · P2

- [ ] `[C]` `docs/BRAND_HANDOVER.md`
- [ ] **Xong khi:** ops làm theo không hỏi

### C3. Brand import pipeline `(7.2)` · P2

- [ ] `[C]` Script **CSV/JSON → catalog → try-on checklist → R2**
- [ ] `[O]` Nếu scrape: dòng trong `BRAND_SOURCE_APPROVALS.md` trước
- [ ] Đo 1 brand ≤ 30 phút; ghi METRICS
- [ ] **Xong khi:** chỉ số tuần 7; không ghi đè edit brand

### C4. PWA/TWA `(9.2)` · P2

- [ ] `[C]` Manifest + SW installable; docs TWA; USER_GUIDE
- [ ] **Xong khi:** Chrome Install app; CI build OK

### C5. Cổng Sprint C

- [ ] Deploy; smoke community + PWA; đọc brand runbook
- [ ] **Xong khi:** C1–C4

---

## Sprint D — Freeze, đo, rc → v1.0.0 (10–14h)

### D1. Feature freeze `(13.1)` · P1

- [ ] Chỉ hotfix + docs; không feature community/catalog/portal mới

### D2. Full test + hồi quy hướng hiện tại `(13.1)` · P1

- [ ] `[C]` mvn / npm test / build / Playwright / pytest
- [ ] `[O]` Hồi quy prod: login → stylist → try-on → mua ngoài → Premium/Brand → community → shop chat → admin MFA
- [ ] **Xong khi:** xanh hoặc P0=0 có lý do ghi

### D3. Docs `(13.2)` · P1

- [ ] `[C]` README Brand Plus+community; API/DEV/ARCH; timeline ✅; ma trận §4 DONE
- [ ] **Xong khi:** review diff docs

### D4. Perf smoke + sổ đo `(8` chỉ số`)` · P1

- [ ] `[O]` `docs/PERF_SMOKE_v1.md` (p95)
- [ ] `[O]` Điền `docs/METRICS_v1_GATE.md` (§7b đặc tả)
- [ ] **Xong khi:** cổng đo theo đặc tả §5.10 / §7b

### D5. Tag `v1.0-rc` `(14` một phần`)`

- [ ] Điều kiện: P0+P1 Code-DoD + Ops-DoD P0 (Sentry events, Uptime, drill ngày, secret tick) + A0 DONE
- [ ] RELEASE_NOTES nháp ghi “rc”
- [ ] **Xong khi:** tag `v1.0-rc` trên git

### D6. Tag `v1.0.0` + handover `(14.*)`

- [ ] P2 xong (C2–C4); METRICS gate pass
- [ ] `[C]` `HANDOVER_v1.0.md` + RELEASE_NOTES cuối
- [ ] `[O]` Thử local theo HANDOVER ≤ 30 phút — ghi thời gian
- [ ] Tag `v1.0.0` + GitHub Release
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
