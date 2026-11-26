# Brand source approvals (scrape / automated ingest)

FitMe **mặc định không scrape**. Catalog brand đi qua **CSV/JSON do brand/ops cung cấp** ([scripts/brand-import/README.md](../scripts/brand-import/README.md)).

Chỉ bật scrape hoặc crawler tự động khi có **xác nhận bằng văn bản/email** từ brand (hoặc nguồn ToS cho phép). Ghi bằng chứng tại đây (không chứa secret).

---

## Mẫu bản ghi

| Ngày | Brand (`key`) | Nguồn URL | Phương thức | Bằng chứng (email/ticket/file) | Người phê duyệt |
|------|---------------|-----------|-------------|--------------------------------|-----------------|
| _YYYY-MM-DD_ | _vd. acme-fashion_ | _https://…_ | _scrape / API export_ | _link hoặc mô tả_ | _tên_ |

---

## Chưa có approval

_(Chưa có dòng nào — mọi ingest tự động từ web bên thứ ba bị từ chối.)_