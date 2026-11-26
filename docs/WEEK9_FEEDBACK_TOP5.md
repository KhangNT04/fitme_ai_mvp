# Sprint C1 — Top 5 đề xuất (bề mặt hiện tại)

> **Ngày:** 2026-11-26  
> **Nguồn:** `docs/test-cases/KNOWN_ISSUES.md`, code discover / try-on / community / portal / auth, ma trận Sprint A–B trong `docs/superpowers/plans/2026-11-26-fitme-v1-completion-plan.md`.

**Xác nhận product:** 2026-11-26 — triển khai toàn bộ.

| # | Bề mặt | Vấn đề (ngắn) | Trạng thái |
|---|--------|---------------|------------|
| 1 | Discover | Trang brand tải toàn bộ catalog một lần, không phân trang | **DONE** |
| 2 | Try-on | Giới hạn IP / phiên thử in-memory — mất khi restart, không chia sẻ đa instance | **DONE** (chấp nhận v1.0, 1 instance; ghi ops) |
| 3 | Community | Service worker PWA chỉ cache shell `/` + `/discover`, không gồm `/community` | **DONE** |
| 4 | Portal (Brand/Admin) | QA doc `12-security.md` vẫn mô tả “không rate limit IP” trong khi BE đã có `IpRateLimiter` | **DONE** |
| 5 | Auth | Đăng ký hàng loạt không giới hạn theo IP (SEC-ABU-02) — test P0 vẫn `@Disabled` | **DONE** |

---

## 1 — Discover: catalog brand không phân trang — DONE

`GET /products?brandId=` trả `PageResult` (`page`/`pageSize`, mặc định 24). FE brand page dùng infinite scroll + “Tải thêm”. Category filter gửi lên BE.

---

## 2 — Try-on: rate limit IP in-memory (INF-14) — DONE (v1.0 accept)

Giữ single-instance Oracle; ghi rõ trong `DEPLOY_ORACLE_CLOUD.md` §8 và `KNOWN_ISSUES` INF-14. V1.1: Redis/DB hoặc Caddy.

---

## 3 — Community: PWA shell — DONE

`sw.js`: `SHELL` gồm `/community`; `CACHE` bump `fitme-shell-v2`.

---

## 4 — Portal: QA doc — DONE

`12-security.md` + `KNOWN_ISSUES` đã phản ánh IP limits (kể cả register).

---

## 5 — Auth: SEC-ABU-02 — DONE

`fitme.rate-limit.register-max` = 10 / 15 phút; `REGISTER_IP_RATE_LIMITED`; bật lại `P0SecurityIntegrationTest#massRegistrationFromOneClient_isThrottled`.

---

## Tóm tắt triển khai C1

| Hành động | Kết quả |
|-----------|---------|
| Tạo tài liệu này | ✅ |
| Sửa code Top 5 | ✅ #1–#5 |
| README / commerce V27 | ✅ (task D) |
