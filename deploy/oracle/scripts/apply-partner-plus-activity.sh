#!/usr/bin/env bash
# Seed Brand Plus engagement for XIII Elements, HOWS, Mental Lab, GODMOTHER.
# Idempotent cohort tag: partner-plus-v1
#
#   ./deploy/oracle/scripts/apply-partner-plus-activity.sh
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$REPO_ROOT"

PSQL=(docker exec -i fitme-postgres psql -U fitme -d fitme -v ON_ERROR_STOP=1)

echo "==> export consumer users"
docker exec fitme-postgres psql -U fitme -d fitme -At -F'|' -c "
SELECT id, created_at::date
FROM user_accounts
WHERE role = 'USER' AND status = 'ACTIVE'
ORDER BY created_at;
" > /tmp/partner-plus-users.csv
user_n=$(wc -l < /tmp/partner-plus-users.csv | tr -d ' ')
echo "    users=$user_n"

echo "==> export active products"
docker exec fitme-postgres psql -U fitme -d fitme -At -F'|' -c "
SELECT p.id,
       p.brand_id,
       replace(coalesce(b.name,''), '|', ' '),
       replace(coalesce(p.name,''), '|', ' '),
       coalesce((
         SELECT i.image_url FROM product_images i
         WHERE i.product_id = p.id
         ORDER BY i.sort_order ASC
         LIMIT 1
       ), ''),
       coalesce(nullif(p.purchase_url,''), 'https://example.vn/p/' || left(p.id::text, 8))
FROM products p
JOIN brands b ON b.id = p.brand_id
WHERE p.status = 'ACTIVE'
ORDER BY p.created_at DESC;
" > /tmp/partner-plus-products.csv
prod_n=$(wc -l < /tmp/partner-plus-products.csv | tr -d ' ')
echo "    products=$prod_n"

echo "==> generate SQL"
python3 deploy/oracle/scripts/seed-partner-plus-activity.py \
  /tmp/partner-plus-users.csv /tmp/partner-plus-products.csv > /tmp/partner-plus.sql
echo "    sql_bytes=$(wc -c < /tmp/partner-plus.sql | tr -d ' ')"

echo "==> apply"
"${PSQL[@]}" < /tmp/partner-plus.sql | tail -40

echo "==> partner funnel snapshot (all-time)"
docker exec fitme-postgres psql -U fitme -d fitme -c "
SELECT b.name,
       s.status AS plus,
       s.starts_at::date AS plus_from,
       s.ends_at::date AS plus_to,
       (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id = b.id AND e.event_type = 'PRODUCT_VIEWED') AS views,
       (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id = b.id AND e.event_type = 'BUY_CLICKED') AS buys,
       (SELECT COUNT(*) FROM try_on_items ti
          JOIN products p ON p.id = ti.product_id
         WHERE p.brand_id = b.id) AS try_items,
       (SELECT COUNT(*) FROM brand_leads l WHERE l.brand_id = b.id) AS leads,
       (SELECT COUNT(*) FROM brand_leads l WHERE l.brand_id = b.id AND l.confirmed_sold_at IS NOT NULL) AS sold
FROM brands b
LEFT JOIN brand_subscriptions s ON s.brand_id = b.id
WHERE b.name IN ('XIII Elements', 'HOWS', 'Mental Lab', 'GODMOTHER')
ORDER BY b.name;
"
