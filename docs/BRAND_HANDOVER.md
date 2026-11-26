# FitMe AI — Bàn giao tài khoản Brand (ops)

Hướng dẫn **1 trang** cho admin/vận hành: cấp quyền đăng nhập Brand Portal sau khi catalog đã import (xem [scripts/brand-import/README.md](../scripts/brand-import/README.md)).

---

## Khi nào dùng

- Brand đã có sản phẩm trên FitMe (seed hoặc import CSV/JSON).
- Tài khoản `ownerEmail` trong catalog đã được tạo backend (mật khẩu ngẫu nhiên — brand **chưa** đăng nhập được).

---

## Checklist bàn giao (≤ 10 phút)

| Bước | Việc cần làm |
|------|----------------|
| 1 | Xác nhận email brand đúng với `ownerEmail` trong catalog (vd. `teelab@fitme.ai` hoặc email thật sau khi đổi). |
| 2 | Admin đăng nhập `{BASE_URL}/admin/login`. |
| 3 | Vào **Quản trị → Tài khoản**, tìm user role **BRAND_OWNER**. |
| 4 | Chọn tài khoản brand → bấm **Đăng nhập** (impersonation / đặt credential). |
| 5 | Nhập **email đăng nhập** (email brand thật nếu đổi) và **mật khẩu mới** (≥ 8 ký tự) → **Lưu**. |
| 6 | Gửi cho brand qua kênh riêng: URL `{BASE_URL}/brand/login`, email, mật khẩu tạm (không gửi qua chat công khai). |
| 7 | Brand đăng nhập, vào **Cài đặt** / đổi mật khẩu ngay; kiểm tra sản phẩm & logo trên dashboard. |

> **`{BASE_URL}`** = URL frontend (vd. `https://fitme-ai-mvp.vercel.app`). Chi tiết đường dẫn: [USER_GUIDE.md](USER_GUIDE.md).

---

## Lưu ý vận hành

- **Khởi động lại backend** không reset mật khẩu/email đã bàn giao.
- Sau khi brand **sửa hồ sơ hoặc sản phẩm đã duyệt**, seed catalog **không ghi đè** lên DB.
- Ảnh catalog được mirror lên R2 khi backend chạy (`CatalogMediaMirrorRunner`); brand thấy URL FitMe, không phụ thuộc CDN nguồn.

---

## Liên quan

- Import catalog: [scripts/brand-import/README.md](../scripts/brand-import/README.md)
- Scrape (chỉ khi có approval): [BRAND_SOURCE_APPROVALS.md](BRAND_SOURCE_APPROVALS.md)
- Hướng dẫn brand sau login: [USER_GUIDE.md](USER_GUIDE.md) — mục Brand Owner