# Perf smoke v1

Đo khi BE nóng (sau vài request warmup).

| Endpoint | N | p50 | p95 | 5xx% | Ngày | Pass (§5.10) |
|---|---|---|---|---|---|---|
| `GET /api/v1/products?limitPerBrand=10` | — | — | — | — | 2026-11-26 | **BLOCKED** — Oracle API unreachable |
| `GET /actuator/health` | — | — | — | — | 2026-11-26 | **BLOCKED** — connection refused / unable to connect |

**Cách đo (gợi ý):**

```bash
# từ máy có curl; lặp 50 lần sau warmup
for i in $(seq 1 50); do
  curl -o /dev/null -s -w "%{time_total}\n" \
    "https://<FITME_API_DOMAIN>/api/v1/products?limitPerBrand=10"
done
```

Pass rc: ghi số liệu. Pass v1.0.0: p95 &lt; 800ms hoặc có issue + kế hoạch nếu 800ms–2s; fail cứng nếu p95 &gt; 2s hoặc 5xx &gt; 1%.
