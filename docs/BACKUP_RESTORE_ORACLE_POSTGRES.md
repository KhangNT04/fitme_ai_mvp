# Backup & restore — Postgres trên Oracle VM

> **Sprint A8 (P0)** · Postgres trong `docker-compose.oracle.yml` (`fitme-postgres`).  
> **Môi trường:** trên VM, thư mục `/opt/fitme`, luôn dùng `--env-file .env.oracle`.

## Nguyên tắc

1. **Luôn backup trước khi chạy migration Flyway trên production** (vd. indexes V46+ ở Sprint B4). Không có dump gần nhất → không `flyway migrate` trên prod.
2. Backup trước mỗi deploy có thay đổi schema hoặc trước drill restore.
3. **Không** ghi mật khẩu vào tài liệu hay ticket công khai; lấy `POSTGRES_*` / `DB_*` từ `.env.oracle` trên VM (xem [`deploy/oracle/.env.oracle.example`](../deploy/oracle/.env.oracle.example)).
4. Lưu file dump ngoài VM (object storage, máy ops, v.v.) — volume Docker không thay thế off-site backup.

## Biến liên quan (`.env.oracle`)

| Biến | Vai trò |
|------|---------|
| `POSTGRES_DB` | Tên database (mặc định `fitme`) |
| `POSTGRES_USER` | User Postgres trong container |
| `POSTGRES_PASSWORD` | Mật khẩu Postgres (chỉ trên VM) |
| `DB_URL` | JDBC backend — `jdbc:postgresql://postgres:5432/fitme` khi dùng Postgres cục bộ |

## Thư mục backup (khuyến nghị)

```bash
mkdir -p /opt/fitme/backups
chmod 700 /opt/fitme/backups
```

Đặt tên file: `fitme-YYYYMMDD-HHMMSS.dump` (custom format, `-Fc`).

## pg_dump (logic backup)

Chạy trên VM trong `/opt/fitme`:

```bash
cd /opt/fitme
STAMP=$(date -u +%Y%m%d-%H%M%S)
DUMP_IN_CONTAINER="/tmp/fitme-${STAMP}.dump"
DUMP_HOST="backups/fitme-${STAMP}.dump"

docker compose -f docker-compose.oracle.yml --env-file .env.oracle exec -T postgres \
  pg_dump -U "${POSTGRES_USER:-fitme}" -d "${POSTGRES_DB:-fitme}" -Fc -f "$DUMP_IN_CONTAINER"

docker cp "fitme-postgres:${DUMP_IN_CONTAINER}" "$DUMP_HOST"
docker compose -f docker-compose.oracle.yml --env-file .env.oracle exec -T postgres rm -f "$DUMP_IN_CONTAINER"

ls -lh "$DUMP_HOST"
```

Ghi chú:

- `POSTGRES_USER` / `POSTGRES_DB` trên shell lấy từ `.env.oracle` (`set -a && source .env.oracle && set +a`) hoặc thay bằng giá trị đã biết từ template (không echo password).
- **Trước migration:** tạo dump, xác nhận kích thước file > 0, sao chép ra ngoài VM, rồi mới deploy backend có migration mới.

## pg_restore (drill / khôi phục)

**Cảnh báo:** restore đè dữ liệu hiện tại. Chỉ drill trên bản sao hoặc cửa sổ bảo trì; dừng traffic ghi nếu có thể.

```bash
cd /opt/fitme
DUMP_HOST="backups/fitme-YYYYMMDD-HHMMSS.dump"   # file drill thật

# Tùy chọn: dừng backend để tránh ghi trong lúc restore
docker compose -f docker-compose.oracle.yml --env-file .env.oracle stop backend

docker cp "$DUMP_HOST" "fitme-postgres:/tmp/restore.dump"

# --clean --if-exists: drop object trước khi tạo lại (cẩn thận trên prod)
docker compose -f docker-compose.oracle.yml --env-file .env.oracle exec -T postgres \
  pg_restore -U "${POSTGRES_USER:-fitme}" -d "${POSTGRES_DB:-fitme}" --clean --if-exists -v /tmp/restore.dump

docker compose -f docker-compose.oracle.yml --env-file .env.oracle exec -T postgres rm -f /tmp/restore.dump
docker compose -f docker-compose.oracle.yml --env-file .env.oracle start backend
```

Sau restore:

1. `curl -sS "https://${FITME_API_DOMAIN}/actuator/health"` → `UP`
2. Đăng nhập smoke + một truy vấn catalog (`/api/v1/products`).
3. Ghi ngày drill ở checklist bên dưới.

## Checklist restore drill (Ops)

| Bước | Mô tả | ✓ |
|------|--------|---|
| 1 | Tạo dump mới (`pg_dump -Fc`) và lưu off-VM | ☑ `/opt/fitme/backups/fitme-20261126-114443.dump` (~1.1M) |
| 2 | Ghi `DUMP_HOST` và SHA256 (vd. `sha256sum`) | ☑ host path above (copy off-VM khi tiện) |
| 3 | Restore vào DB (drill hoặc staging) bằng `pg_restore` | ☑ restore vào DB phụ `fitme_drill` (66 public tables) rồi DROP |
| 4 | Backend health `UP`; smoke login + products | ☑ health UP; products qua FE proxy 200 |
| 5 | Cập nhật dòng drill bên dưới | ☑ |

**Drill đã chạy:** 2026-11-26 — agent SSH `ubuntu@213.35.112.238` — dump + restore side-DB (không đè prod).

## Vận hành định kỳ

| Khi nào | Hành động |
|---------|-----------|
| Trước Flyway trên prod | Bắt buộc `pg_dump` |
| Trước thay đổi lớn `.env.oracle` / cutover DB | Dump + snapshot ghi chú config |
| Hàng tuần (khuyến nghị) | Dump + 1 bản off-VM; giữ ≥ 2 bản gần nhất |

Compose tham chiếu: [`docker-compose.oracle.yml`](../docker-compose.oracle.yml) · Deploy: [`DEPLOY_ORACLE_CLOUD.md`](./DEPLOY_ORACLE_CLOUD.md).

---

## Phụ lục A — Failover Neon / Render (backup lạnh)

Stack chính hiện tại: **Oracle VM + Postgres cục bộ** (hoặc có thể vẫn trỏ Neon theo `DB_URL` — xem `.env.oracle`). Neon và Render giữ vai trò **backup / cutover** như tài liệu gốc:

| Tài liệu | Nội dung |
|----------|----------|
| [`DEPLOY_VERCEL_RENDER_NEON.md`](./DEPLOY_VERCEL_RENDER_NEON.md) | Vercel (FE) + Render (BE cũ) + Neon Postgres |
| [`DEPLOY_ORACLE_CLOUD.md`](./DEPLOY_ORACLE_CLOUD.md) §7 | Cutover Oracle ↔ Render; rollback webhook PayOS / `BACKEND_INTERNAL_URL` |

**Neon → Oracle (một lần / đồng bộ):** từ máy có `pg_dump`/`psql`, dump Neon (connection string trong Neon dashboard, **không** commit) → `pg_restore` vào `fitme-postgres` như trên. Đặt `DB_URL=jdbc:postgresql://postgres:5432/fitme` trong `.env.oracle` → redeploy.

**Oracle down → Render:** Resume service Render, đổi Vercel `BACKEND_INTERNAL_URL` và webhook PayOS theo §7 `DEPLOY_ORACLE_CLOUD.md`. DB vẫn là Neon nếu prod đang dùng Neon; nếu chỉ có Postgres trên VM, cần restore Neon từ dump gần nhất trước khi cutover.

**Không** lưu connection string Neon hoặc mật khẩu trong repo — chỉ trong Neon console / secret store / `.env.oracle` trên VM.