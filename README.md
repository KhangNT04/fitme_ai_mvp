# FitMe AI

[![CI](https://github.com/KhangNT04/fitme_ai_mvp/actions/workflows/ci.yml/badge.svg)](https://github.com/KhangNT04/fitme_ai_mvp/actions/workflows/ci.yml)

> **Lưu ý sản phẩm (V27):** FitMe **không còn** giỏ hàng, checkout, đơn hàng in-app hay đối soát seller trên web. Người dùng mua tại website/cửa hàng brand qua link **Mua tại cửa hàng gốc**; FitMe thu phí brand qua **Brand Plus** và bán **FitMe Premium**. Các mục giỏ hàng / vận đơn trong README phía dưới là di sản tài liệu cũ — xem [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) và [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md).

Web app thời trang cá nhân hóa bằng AI dành cho Gen Z — tư vấn phối đồ, thử đồ AI với Fitken, gói FitMe Pro (49.000đ/tháng), nhận thưởng, thư viện ảnh outfit và mua sắm trực tiếp trong ứng dụng (giỏ hàng, thanh toán PayOS/COD, đối soát seller, vận đơn). Hỗ trợ song song kênh bán ngoài (Shopee/TikTok/website brand).

## Kiến trúc

Chi tiết: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · API: [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) · Sử dụng: [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) · Dev: [`docs/DEVELOPER_GUIDE.md`](docs/DEVELOPER_GUIDE.md)

| Thành phần | Công nghệ |
|------------|-----------|
| Backend | Java 21, Spring Boot 3.3, PostgreSQL, Flyway, JWT |
| Frontend | Next.js App Router, TypeScript, TailwindCSS, TanStack Query, Zustand |
| DevOps | Docker Compose |

## Yêu cầu

- Java 21+
- Maven 3.9+
- Node.js 20+
- Docker & Docker Compose (khuyến nghị)

## Luồng 3 vai trò (MVP)

### USER (Người dùng)
1. Đăng ký / đăng nhập tại `/auth/register`, `/auth/login` (nhận ngay 5 Fitken dùng thử khi khởi tạo ví)
2. Tư vấn AI và thử đồ AI với Fitken (`1 Fitken = 1 lượt thử đồ AI`)
3. Mua gói FitMe Pro 49.000đ/tháng tại `/pricing` (15 Fitken + cá nhân hóa sâu)
4. Tích lũy Fitken tại `/rewards` (chuỗi điểm danh 3 ngày +1, chia sẻ bài đăng +2, đánh giá có ảnh +3)
5. Lưu trữ và xem lại outfit tại `/profile/gallery`
6. Mua hàng in-app: thêm vào giỏ `/cart`, quản lý sổ địa chỉ `/profile/addresses`, thanh toán COD hoặc PayOS tại `/checkout`, theo dõi vận đơn tại `/orders`

### BRAND_OWNER (Đối tác thương hiệu / Seller)
1. Đăng ký USER → gửi đơn tại `/brand/onboarding`
2. Chờ admin duyệt — theo dõi tại `/brand/pending`
3. Sau khi duyệt: **đăng xuất và đăng nhập lại** → portal `/brand/login` (dashboard **hoàn toàn miễn phí**, không thu phí gói brand)
4. Quản lý catalog sản phẩm, xem analytics hành vi người dùng
5. Xử lý đơn hàng seller tại `/brand/orders`: xác nhận, đóng gói, tạo vận đơn giao hàng
6. Cài đặt tài khoản ngân hàng nhận tiền và theo dõi đối soát doanh thu tại `/brand/settlements`

### ADMIN
1. Đăng nhập `/admin/login` (tài khoản seed hoặc DB)
2. Duyệt brand (nâng role USER → BRAND_OWNER), duyệt/flag sản phẩm
3. Giám sát đơn hàng toàn sàn (`/admin/orders`) và tạo kỳ đối soát seller (`/admin/settlements`)
4. Quản lý duyệt bài đăng chia sẻ nhận thưởng (`/admin/rewards`) và kiểm duyệt đánh giá (`/admin/reviews`)
5. Điều chỉnh ví Fitken người dùng và cấu hình gói dịch vụ consumer (`/admin/billing/plans`)
6. Quản lý rules, flagged links, privacy requests, try-on monitoring

**Tài khoản demo (seed):** `admin@fitme.ai`, `user@fitme.ai`, mỗi brand thật một tài khoản (`teelab@fitme.ai`, …) — xem bảng và cách lấy mật khẩu bên dưới.

## Chạy nhanh với Docker

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: http://localhost:3000
- API (qua proxy FE): http://localhost:3000/api/v1
- Backend trực tiếp (dev compose): http://localhost:8080/api/v1
- Swagger UI: http://localhost:8080/swagger-ui.html

## Local pre-deploy (test AI trước Vercel/Render)

Stack riêng với Gemini + ai-vton, cấu hình mirror Render:

```powershell
copy .env.local.example .env.local   # điền GEMINI_API_KEY
.\scripts\dev-local.ps1
```

```bash
cp .env.local.example .env.local
./scripts/dev-local.sh
```

- App: http://localhost:3000 (Postgres port **5432**)
- Hot-reload: `.\scripts\dev-local.ps1 -Native`

Chi tiết: [`docs/LOCAL_AI_DEV.md`](docs/LOCAL_AI_DEV.md)

## Deploy môi trường test (staging)

Dùng stack Docker riêng với secrets bắt buộc, Postgres nội bộ, API proxy qua frontend (truy cập được qua IP server):

```powershell
# Windows
.\scripts\deploy-test.ps1
```

```bash
# Linux / macOS
cp .env.test.example .env.test   # chỉnh PUBLIC_APP_URL + secrets
./scripts/deploy-test.sh
```

Chi tiết: [`docs/DEPLOY_TEST.md`](docs/DEPLOY_TEST.md) · Hướng dẫn user truy cập URL deploy: [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md#1-truy-cập-app--đường-dẫn-deploy)

## Deploy production (Vercel + Oracle Cloud + Neon) — backend chính

Backend Spring Boot + `ai-vton` + Caddy chạy **always-on** trên 1 VM Oracle Cloud Always Free (ARM Ampere A1, Singapore, Docker) — $0, không sleep, cùng khu vực với Neon:

| Dịch vụ | Vai trò |
|---------|---------|
| [Vercel](https://vercel.com) | Frontend Next.js |
| **Oracle Cloud VM** (Docker) | **Backend Spring Boot + ai-vton — chính, always-on** |
| [Neon](https://neon.tech) | PostgreSQL |
| [Cloudflare R2](https://developers.cloudflare.com/r2/) | Ảnh user / try-on / catalog |
| [Render](https://render.com) free | Backend — **backup lạnh** (suspend) khi VM gặp sự cố |

Hướng dẫn đầy đủ (tạo VM, firewall, env, cutover, rollback): [`docs/DEPLOY_ORACLE_CLOUD.md`](docs/DEPLOY_ORACLE_CLOUD.md) · Phương án VPS trả phí: [`docs/DEPLOY_HETZNER_VPS.md`](docs/DEPLOY_HETZNER_VPS.md)

## Deploy free cloud (Vercel + Render + Neon) — backup / dev nhanh

Stack **0 đồng**, link public `https://*.vercel.app` — dùng làm **backup** cho backend chính ở trên, hoặc để dev/test nhanh không cần quản lý VPS:

| Dịch vụ | Vai trò |
|---------|---------|
| [Vercel](https://vercel.com) | Frontend Next.js |
| [Render](https://render.com) free | Backend Spring Boot (Docker) — **backup** |
| [Neon](https://neon.tech) free | PostgreSQL |

Hướng dẫn từng bước: [`docs/DEPLOY_VERCEL_RENDER_NEON.md`](docs/DEPLOY_VERCEL_RENDER_NEON.md) · User dùng link deploy: [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md#1-truy-cập-app--đường-dẫn-deploy)

Template biến môi trường: [`.env.cloud.example`](.env.cloud.example)

## Chạy local (development)

### 1. PostgreSQL

```bash
docker compose up postgres -d
```

### 2. Backend

```bash
cd backend
mvn spring-boot:run
```

### 3. Frontend

```bash
cd frontend
cp .env.local.example .env.local   # hoặc tạo .env.local
npm install
npm run dev
```

Frontend: http://localhost:3000

## Tài khoản demo (seed tự động)

| Email | Vai trò |
|-------|---------|
| admin@fitme.ai | Admin |
| teelab@, dirtycoins@, regods@, ulzzang@, lenclothing@, hagoo@, gumac@fitme.ai | Brand Owner — mỗi tài khoản một brand thật |
| brand@fitme.ai | Brand Owner chưa có brand (luồng đăng ký brand) |
| user@fitme.ai | User |

Mật khẩu của `admin@`, `brand@`, `user@`, `premium@` là giá trị `FITME_SEED_PASSWORD` lúc seed (không ghi trong tài liệu; không có giá trị mặc định — để trống thì các tài khoản này nhận mật khẩu ngẫu nhiên). Tài khoản brand thật (`teelab@`, …) luôn được tạo với mật khẩu ngẫu nhiên không ai biết; admin bàn giao cho brand tại **Quản trị → Tài khoản → Đăng nhập** (đổi email/mật khẩu). Chỉ dev/CI mới bật `FITME_SEED_CATALOG_OWNER_LOGIN=true` để các tài khoản này dùng `FITME_SEED_PASSWORD` (bị bỏ qua trên profile `prod`).

## Luồng demo chính

1. Vào trang chủ → **Bắt đầu tư vấn outfit** (không cần đăng nhập)
2. Thử đồ AI (1 Fitken/lượt) hoặc mua gói FitMe Pro (49k/tháng) tại `/pricing`
3. Tích lũy Fitken qua trang Nhận thưởng (`/rewards`: điểm danh, chia sẻ link, đánh giá có ảnh)
4. Thêm sản phẩm vào giỏ hàng (`/cart`), đặt hàng COD / PayOS (`/checkout`), xem trạng thái đơn (`/orders`)
5. Lưu outfit vào thư viện ảnh phối đồ cá nhân (`/profile/gallery`)
6. Brand portal (`/brand/login`) — dashboard miễn phí, quản lý sản phẩm, xử lý đơn seller (`/brand/orders`), xem đối soát (`/brand/settlements`)
7. Admin portal (`/admin/login`) — duyệt brand/sản phẩm, giám sát đơn hàng, tạo đối soát seller, duyệt thưởng & review

## Cấu trúc thư mục

```
fitme/
  backend/          Spring Boot modular monolith
  frontend/         Next.js App Router
  docker-compose.yml
  FitMe_AI_*_GUIDE.md
```

## API chính

Base path: `/api/v1`

- `POST /sessions/anonymous` — tạo session ẩn danh
- `GET /products` — danh sách sản phẩm
- `POST /recommendations` — tạo gợi ý outfit
- `GET /me/fitken` — thông tin ví Fitken & gói Pro
- `GET /plans` — danh sách gói cước consumer
- `POST /me/subscription/checkout` — tạo thanh toán gói Pro qua PayOS
- `GET|POST /rewards/**` — điểm danh, nộp link chia sẻ, tóm tắt nhận thưởng
- `GET|POST|PATCH|DELETE /cart/**` — giỏ hàng in-app
- `POST /orders` — đặt hàng trong app (COD / PayOS)
- `POST /redirects/buy-click` — track click chuyển hướng mua ngoài (phương án phụ)
- `POST /auth/login` — đăng nhập JWT
- `POST /auth/register` → gửi mã xác nhận tới email (SMTP) → `POST /auth/verify-email`

Header cho session ẩn danh: `X-Anonymous-Session: <token>`

## Lưu ý sản phẩm

- FitMe AI hỗ trợ mua sắm in-app trực tiếp (giỏ hàng, thanh toán COD/PayOS, tách đơn seller, quản lý vận đơn và đối soát doanh thu), đồng thời vẫn giữ link chuyển hướng ngoài làm kênh bổ trợ.
- Preview AI là **minh họa tham khảo**, không đảm bảo giống thật 100%
- Analytics brand chỉ hiển thị dữ liệu **tổng hợp**, không expose ảnh/số đo người dùng

## Kiểm thử (Testing)

### CI (GitHub Actions)

Mỗi PR/push chạy: backend `mvn test`, frontend `npm test` + `npm run build`, E2E `smoke-routes` + `role-flows`.

Workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml)

E2E local (Linux/macOS): `bash scripts/ci-e2e.sh`

### Backend (JUnit + Testcontainers)

```bash
cd backend
mvn test
```

28 integration/unit tests: session, profile, recommendation, redirect, security, URL validation.

**Full QA (2026-06-24):** **40** tests — thêm wardrobe, photo upload, try-on, brand/admin products, analytics.  
Chi tiết: [`docs/QA_REPORT.md`](docs/QA_REPORT.md)

Yêu cầu: Docker Desktop đang chạy (PostgreSQL test container).

### Frontend (Vitest)

```bash
cd frontend
npm test
```

**OneDrive workaround:** Vitest/build trên đường dẫn OneDrive có thể fail — chạy từ bản copy tạm:

```powershell
xcopy /E /I /Y "%CD%" "$env:TEMP\fitme-fe-vitest"
cd $env:TEMP\fitme-fe-vitest\frontend
npm test
```

**Full QA:** **28+** unit tests — thêm `product-mapper`, `upload-api` normalize.

### E2E (Playwright)

```bash
cd frontend
npm run dev          # terminal 1
npm run test:e2e     # terminal 2
npm run test:e2e:roles   # 29 luồng 3-role (brand form có URL ảnh)
```

Reset password E2E (`e2e/reset-password.spec.ts`): backend cần `FITME_TEST_EXPOSE_RESET_TOKENS=true`.

**Brand sản phẩm:** ảnh nhập bằng **URL** (1 URL/dòng), không upload file lên cloud trong MVP.

**Full QA:** **72+** E2E tests — 6 luồng tài liệu + smoke routes + auth/RBAC + brand/admin portal full + AI/try-on sub-pages + saved-outfits.

Yêu cầu: Backend `:8080` + frontend `:3000` đang chạy (xem [`docs/QA_REPORT.md`](docs/QA_REPORT.md)).

```bash
bash scripts/test-all.sh   # chạy BE + FE unit (từ repo root)
```

### Test từng flow / màn hình (Windows)

Chạy unit + E2E **từng spec** (mỗi file = một luồng hoặc nhóm màn hình), có bảng kết quả:

```powershell
.\scripts\test-flows.ps1
# hoặc từ frontend:
npm run test:flows
```

Chỉ E2E (bỏ unit):

```powershell
.\scripts\test-flows.ps1 -E2eOnly
```

Yêu cầu: backend `:8080` + frontend `:3000` đang chạy.

### Acceptance criteria đã verify qua test

- Anonymous session + profile save + recommendation generation
- Buy click tracking trước redirect
- GET `/recommendations/saved` sau khi lưu outfit
- Session link-to-user migrate dữ liệu session
- WardrobeMode enum đồng bộ FE/BE
- Role guard brand/admin (middleware + login validation)

## Seed config (tùy chọn)

Trong `application.yml` hoặc env:

```yaml
fitme.seed.admin-email: admin@fitme.ai
fitme.seed.brand-email: brand@fitme.ai
fitme.seed.user-email: user@fitme.ai
fitme.seed.password: ${FITME_SEED_PASSWORD}
fitme.catalog-media.mirror-enabled: true   # sao chép ảnh catalog về kho media FitMe sau khi khởi động
```

Chủ brand của catalog lấy từ `ownerEmail` trong `seed/fashion-catalog.json`; brand trong `retiredBrands` bị tạm ngưng (ẩn sản phẩm, gỡ chủ).

## Tài liệu

| Tài liệu | Đối tượng |
|----------|-----------|
| [Hướng dẫn sử dụng 3 role + test](docs/USER_GUIDE.md) | QA, PM, demo, **người dùng bản deploy** |
| [Hướng dẫn developer](docs/DEVELOPER_GUIDE.md) | Dev mới onboard |
| [Kiến trúc](docs/ARCHITECTURE.md) | Overview kỹ thuật |
| [API contract](docs/API_CONTRACT.md) | Mapping FE ↔ BE |
| [QA report](docs/QA_REPORT.md) | Kết quả regression |

### Tài liệu phát triển (legacy)

- [Backend Development Guide](FitMe_AI_BACKEND_DEVELOPMENT_GUIDE.md)
- [Frontend Development Guide](FitMe_AI_FRONTEND_DEVELOPMENT_GUIDE.md)
