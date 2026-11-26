# Brand catalog import (CSV/JSON) — ≤ 30 phút / brand

**Mặc định:** không scrape. Chuẩn bị file từ brand hoặc export chính thức → validate → merge vào `backend/src/main/resources/seed/fashion-catalog.json` → restart → kiểm tra try-on & R2 → bàn giao credential.

Scrape chỉ khi có dòng trong [docs/BRAND_SOURCE_APPROVALS.md](../../docs/BRAND_SOURCE_APPROVALS.md).

---

## 1. Chuẩn bị dữ liệu (5–10 phút)

- Thu **JSON** (ưu tiên) hoặc **CSV** từ brand: tên SP, `purchaseUrl`, ảnh gallery, **một ảnh try-on** (người mặc / flat lay rõ sản phẩm).
- Mỗi brand cần: `key` (slug), `name`, `ownerEmail`, `logoUrl`, `products[]`.
- Tham chiếu schema: [examples/brand-template.json](./examples/brand-template.json) và block mẫu trong `fashion-catalog.json`.

**CSV → JSON:**

```bash
node scripts/brand-import/csv_to_brand_json.mjs scripts/brand-import/examples/brand-template.csv \
  --key demo-brand --name "Demo Brand" --out /tmp/demo-brand.json
```

Cột bắt buộc: `name`, `purchaseUrl`, `images` (URL phân cách `|`), `tryOnImage`.

---

## 2. Validate (2 phút)

```bash
node scripts/brand-import/validate_catalog.mjs path/to/brand-draft.json
```

Exit `0` = đủ trường bắt buộc trên mọi sản phẩm (`name`, `purchaseUrl`, `images`, `tryOnImage`). Sửa lỗi in ra stderr trước khi merge.

---

## 3. Merge vào `fashion-catalog.json` (5–10 phút)

1. Mở `backend/src/main/resources/seed/fashion-catalog.json`.
2. Tăng `version` nếu team quy ước bump khi đổi seed.
3. Thêm/update entry trong `brands[]` (cùng `key`) hoặc brand mới.
4. Đặt `itemId` ổn định (SKU / id shop) cho từng sản phẩm.
5. Không xóa brand đang live trừ khi chuyển vào `retiredBrands`.

---

## 4. Restart / sync (5 phút)

| Môi trường | Việc cần làm |
|------------|----------------|
| Local | Restart backend; `FITME_SEED_FASHION_REFRESH=true` (mặc định) để `FashionCatalogSeeder` đồng bộ SP mới/chưa chỉnh bởi brand. |
| Prod | Deploy backend mới **hoặc** restart service; đảm bảo refresh catalog seed bật theo [DEPLOY_VERCEL_RENDER_NEON.md](../../docs/DEPLOY_VERCEL_RENDER_NEON.md). |

Brand đã chỉnh sản phẩm trên portal: bản ghi DB **không** bị seed ghi đè.

---

## 5. Try-on image checklist (5 phút)

- [ ] Mỗi SP có `tryOnImage` HTTPS, không watermark che sản phẩm.
- [ ] Ảnh try-on khớp category/giới tính mục tiêu (`targetGender` nếu có).
- [ ] Trên `{BASE_URL}/products/{id}` — thử **Thử mặc AI** với 1 ảnh người dùng mẫu.
- [ ] Không dùng URL CDN tạm hết hạn; ưu tiên URL ổn định hoặc chờ mirror R2.

---

## 6. R2 mirror (nền, sau startup)

`CatalogMediaMirrorRunner` tải logo + ảnh SP về R2 (prod) hoặc `uploads/` (local). Kiểm tra:

- Log backend không lỗi mirror hàng loạt.
- Ảnh SP trên discover mở từ domain FitMe/R2, không chỉ Shopee CDN.

Tắt mirror (CI): `FITME_CATALOG_MIRROR_ENABLED=false`.

---

## 7. Handover credential

Làm theo [docs/BRAND_HANDOVER.md](../../docs/BRAND_HANDOVER.md): Admin → **Tài khoản** → **Đăng nhập** → brand vào `/brand/login` → đổi mật khẩu.

---

## Tệp trong thư mục này

| File | Mục đích |
|------|----------|
| `validate_catalog.mjs` | Kiểm tra JSON brand/catalog |
| `examples/brand-template.json` | Mẫu 1 brand, 2 SP giả |