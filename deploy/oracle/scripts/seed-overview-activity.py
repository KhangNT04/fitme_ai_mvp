#!/usr/bin/env python3
"""Seed Platform Health + Outfit Photo Library counters for admin System Overview.

Dashboard wiring (AnalyticsService / GalleryService):
  - Tư vấn AI     = analytics_events WHERE event_type = 'RECOMMENDATION_GENERATED'
  - Thử mặc AI    = analytics_events WHERE event_type = 'TRY_ON_STARTED'
  - Try-on success feel also needs TRY_ON_GENERATED (+ some FAILED preview_generations)
  - Thư viện ảnh  = outfit_gallery_images (deleted_at IS NULL)

Existing seed-demo-world.py wrote demo.try_on events, so overview AI counters stay at 0.
This script is additive + idempotent (seed tag overview-activity) and reuses live users/products.

Usage on the VM (or locally with exported CSVs):
  # users: id|created_at
  # products: id|brand_id|name|image_url
  python3 deploy/oracle/scripts/seed-overview-activity.py \\
      /tmp/overview-users.csv /tmp/overview-products.csv > /tmp/overview-activity.sql
  docker compose ... exec -T postgres psql -U fitme -d fitme -v ON_ERROR_STOP=1 < /tmp/overview-activity.sql

Or: ./deploy/oracle/scripts/apply-overview-activity.sh
"""
from __future__ import annotations

import csv
import json
import random
import sys
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    TZ = ZoneInfo("Asia/Ho_Chi_Minh")
except Exception:
    TZ = timezone(timedelta(hours=7))

SEED = 20261128
rng = random.Random(SEED)
TODAY = date.today()
SEED_TAG = "overview-activity"

# Approximate targets given ~145 users / ~141 active (with market noise).
TARGET_REC_EVENTS = 113  # ~80% of active, multi-session noise → mid 90–130
TARGET_TRY_STARTED = 53  # ~37% conversion feel
TRY_SUCCESS_RATE = 0.89  # not 100%; leaves room for ≥85% gate without perfection
TARGET_GALLERY = 47
TARGET_GALLERY_USERS = 34
TARGET_GALLERY_LAST7 = 13
PENDING_BRANDS = 3
PENDING_PRODUCTS = 14


@dataclass
class User:
    id: str
    created: date


@dataclass
class Product:
    id: str
    brand_id: str
    name: str
    image_url: str


def sql_str(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def ts(day: date, hour: int | None = None, minute: int | None = None) -> str:
    h = hour if hour is not None else rng.randint(8, 21)
    m = minute if minute is not None else rng.randint(0, 59)
    # Weekday daytime bias; weekends later mornings.
    if day.weekday() >= 5 and hour is None:
        h = rng.randint(10, 22)
    dt = datetime(day.year, day.month, day.day, h, m, rng.randint(0, 59), tzinfo=TZ)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def jitter_day(user: User, within_days: int = 30) -> date:
    earliest = max(user.created, TODAY - timedelta(days=within_days))
    span = max(0, (TODAY - earliest).days)
    if span == 0:
        return TODAY
    # Soft weekday preference + occasional weekend spike.
    for _ in range(8):
        d = earliest + timedelta(days=rng.randint(0, span))
        if d.weekday() < 5 or rng.random() < 0.38:
            return d
    return earliest + timedelta(days=rng.randint(0, span))


def load_users(path: Path) -> list[User]:
    rows: list[User] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) < 2:
                continue
            uid = parts[0].strip()
            raw = parts[1].strip()[:10]
            try:
                created = date.fromisoformat(raw)
            except ValueError:
                created = TODAY - timedelta(days=rng.randint(5, 40))
            rows.append(User(id=uid, created=created))
    if not rows:
        raise SystemExit("no users loaded")
    return rows


def load_products(path: Path) -> list[Product]:
    rows: list[Product] = []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="|")
        for parts in reader:
            if len(parts) < 4:
                continue
            image = parts[3].strip()
            if not image.startswith("http"):
                continue
            rows.append(
                Product(
                    id=parts[0].strip(),
                    brand_id=parts[1].strip(),
                    name=parts[2].strip(),
                    image_url=image,
                )
            )
    if len(rows) < 10:
        raise SystemExit("need ≥10 products with image URLs")
    return rows


def emit(sql: str) -> None:
    print(sql.rstrip() + ("" if sql.rstrip().endswith(";") else ";"))


def meta(extra: dict | None = None) -> str:
    payload = {"seed": SEED_TAG}
    if extra:
        payload.update(extra)
    return sql_str(json.dumps(payload, ensure_ascii=False))


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(
            "usage: seed-overview-activity.py users.csv products.csv\n"
            "  users: id|created_at\n"
            "  products: id|brand_id|name|image_url"
        )

    users = load_users(Path(sys.argv[1]))
    products = load_products(Path(sys.argv[2]))
    rng.shuffle(users)

    emit("-- FitMe admin overview activity seed (idempotent)")
    emit(f"-- seed={SEED} tag={SEED_TAG} generated={datetime.now(timezone.utc).isoformat()}")
    emit("BEGIN;")

    # --- wipe previous overview-activity cohort only (keep live catalog / demo users)
    emit(
        f"""
DELETE FROM outfit_gallery_images
WHERE preview_source = 'SEED_OVERVIEW'
   OR image_url LIKE '%#seed={SEED_TAG}%';

UPDATE try_on_requests
SET preview_generation_id = NULL
WHERE occasion = '[{SEED_TAG}]'
   OR preview_generation_id IN (
        SELECT id FROM preview_generations
        WHERE error_message LIKE '%[{SEED_TAG}]%'
           OR preview_image_url LIKE '%#seed={SEED_TAG}%'
   );

DELETE FROM preview_generations
WHERE error_message LIKE '%[{SEED_TAG}]%'
   OR preview_image_url LIKE '%#seed={SEED_TAG}%'
   OR try_on_request_id IN (
        SELECT id FROM try_on_requests WHERE occasion = '[{SEED_TAG}]'
   );

DELETE FROM analytics_events
WHERE metadata->>'seed' = '{SEED_TAG}'
   OR event_type = 'demo.try_on';

DELETE FROM recommendation_items
WHERE recommendation_id IN (
  SELECT id FROM recommendations WHERE title LIKE '%[{SEED_TAG}]%'
);
DELETE FROM recommendations WHERE title LIKE '%[{SEED_TAG}]%';

DELETE FROM try_on_items
WHERE try_on_request_id IN (
  SELECT id FROM try_on_requests WHERE occasion = '[{SEED_TAG}]'
);
DELETE FROM try_on_requests WHERE occasion = '[{SEED_TAG}]';

DELETE FROM product_images
WHERE product_id IN (
  SELECT id FROM products WHERE name LIKE '%[{SEED_TAG}]%'
);
DELETE FROM products WHERE name LIKE '%[{SEED_TAG}]%';
DELETE FROM brands WHERE name LIKE '%[{SEED_TAG}]%';
"""
    )

    # --- pending moderation queue (synthetic, keeps live catalog intact)
    pending_brand_ids: list[str] = []
    brand_names = [
        "Lane Atelier",
        "Phố Cotton Co.",
        "Mây Softwear",
    ]
    for i in range(PENDING_BRANDS):
        bid = str(uuid.uuid4())
        pending_brand_ids.append(bid)
        created = TODAY - timedelta(days=rng.randint(1, 9))
        emit(
            "INSERT INTO brands "
            "(id, name, description, contact_email, status, created_at, updated_at) "
            f"VALUES ('{bid}'::uuid, {sql_str(brand_names[i] + f' [{SEED_TAG}]')}, "
            f"{sql_str('Hồ sơ brand chờ duyệt — seed overview')}, "
            f"{sql_str(f'pending.brand{i+1}@example.vn')}, 'PENDING', "
            f"'{ts(created)}'::timestamp, '{ts(created)}'::timestamp);"
        )

    pending_product_names = [
        "Áo thun essentials",
        "Quần jean ống rộng",
        "Áo sơ mi linen",
        "Chân váy midi",
        "Áo khoác nhẹ",
        "Quần short kaki",
        "Đầm suông cotton",
        "Áo polo basic",
        "Quần Tây slim",
        "Áo cardigan mỏng",
        "Chân váy chữ A",
        "Áo blouse công sở",
        "Quần jogger",
        "Áo len cổ tròn",
        "Set đồ đi làm",
        "Áo crop denim",
    ]
    for i in range(PENDING_PRODUCTS):
        pid = str(uuid.uuid4())
        brand_id = pending_brand_ids[i % len(pending_brand_ids)]
        created = TODAY - timedelta(days=rng.randint(0, 6))
        price = int(rng.choice([159000, 189000, 229000, 279000, 319000, 349000, 399000]) + rng.randint(-7000, 9000))
        src = rng.choice(products)
        emit(
            "INSERT INTO products "
            "(id, brand_id, name, description, category, price, currency, status, "
            "purchase_url, stock_status, ai_try_on_eligible, created_at, updated_at) "
            f"VALUES ('{pid}'::uuid, '{brand_id}'::uuid, "
            f"{sql_str(pending_product_names[i % len(pending_product_names)] + f' [{SEED_TAG}]')}, "
            f"{sql_str('Sản phẩm chờ duyệt moderation')}, "
            f"{sql_str(rng.choice(['Áo thun', 'Quần jean', 'Áo sơ mi', 'Đầm', 'Áo khoác']))}, "
            f"{price}, 'VND', 'PENDING_REVIEW', "
            f"{sql_str('https://example.vn/pending/' + pid[:8])}, 'IN_STOCK', FALSE, "
            f"'{ts(created)}'::timestamp, '{ts(created)}'::timestamp);"
        )
        emit(
            "INSERT INTO product_images (id, product_id, image_url, image_type, sort_order) "
            f"VALUES (gen_random_uuid(), '{pid}'::uuid, {sql_str(src.image_url)}, 'MAIN', 0);"
        )

    # --- AI consultations (recommendations + events)
    consult_users = users[: max(1, int(round(len(users) * 0.71)))]
    rec_events = 0
    titles = [
        "Gợi ý đi cà phê",
        "Set đi học gọn",
        "Outfit cuối tuần",
        "Tone trung tính",
        "Mix công sở nhẹ",
        "Streetwear tối giản",
    ]
    while rec_events < TARGET_REC_EVENTS:
        u = consult_users[rec_events % len(consult_users)]
        day = jitter_day(u, 30)
        # Multi-session: some users get a 2nd/3rd hit naturally via loop.
        rid = str(uuid.uuid4())
        product = rng.choice(products)
        emit(
            "INSERT INTO recommendations "
            "(id, user_id, title, style_label, confidence, status, saved, stylist_source, created_at) "
            f"VALUES ('{rid}'::uuid, '{u.id}'::uuid, "
            f"{sql_str(rng.choice(titles) + f' [{SEED_TAG}]')}, "
            f"{sql_str(rng.choice(['Casual', 'Minimal', 'Smart casual', 'Streetwear']))}, "
            f"'{rng.choice(['HIGH', 'MEDIUM', 'MEDIUM', 'LOW'])}', 'GENERATED', "
            f"{'TRUE' if rng.random() < 0.18 else 'FALSE'}, 'RULES', "
            f"'{ts(day)}'::timestamp);"
        )
        emit(
            "INSERT INTO recommendation_items "
            "(id, recommendation_id, product_id, role, source_type, display_name, "
            "selected_size, selected_color, price, sort_order) "
            f"VALUES (gen_random_uuid(), '{rid}'::uuid, '{product.id}'::uuid, "
            f"'{rng.choice(['TOP', 'BOTTOM', 'OUTERWEAR', 'DRESS'])}', 'CATALOG', "
            f"{sql_str(product.name[:120] or 'Item')}, "
            f"{sql_str(rng.choice(['S', 'M', 'L']))}, "
            f"{sql_str(rng.choice(['Đen', 'Trắng', 'Be', 'Xám']))}, "
            f"{rng.randint(15, 55) * 10000}, 0);"
        )
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, recommendation_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'RECOMMENDATION_GENERATED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{rid}'::uuid, "
            f"{meta({'kind': 'consultation'})}, '{ts(day)}'::timestamp);"
        )
        rec_events += 1

    # --- AI try-on: started + generated (+ a few failures)
    try_pool = consult_users[: max(1, int(round(len(consult_users) * 0.52)))]
    # Top up from remaining users for conversion noise.
    extras = [u for u in users if u not in try_pool]
    while len(try_pool) < min(TARGET_TRY_STARTED, len(users)):
        if not extras:
            break
        try_pool.append(extras.pop(0))

    started = 0
    generated = 0
    gallery_plan: list[tuple[User, str, str, Product, date, bool]] = []  # user, try_on_id, preview_id, product, day, save

    success_target = max(1, int(round(TARGET_TRY_STARTED * TRY_SUCCESS_RATE)))
    fail_target = max(2, TARGET_TRY_STARTED - success_target)

    while started < TARGET_TRY_STARTED:
        u = try_pool[started % len(try_pool)]
        day = jitter_day(u, 28)
        tid = str(uuid.uuid4())
        product = rng.choice(products)
        preview_id = str(uuid.uuid4())
        succeed = generated < success_target and (started >= fail_target or rng.random() < TRY_SUCCESS_RATE)
        status = "COMPLETED" if succeed else "FAILED"
        emit(
            "INSERT INTO try_on_requests "
            "(id, user_id, occasion, preferred_fit, status, saved, preview_mode, created_at, updated_at) "
            f"VALUES ('{tid}'::uuid, '{u.id}'::uuid, {sql_str('[' + SEED_TAG + ']')}, "
            f"'{rng.choice(['SLIM', 'REGULAR', 'RELAXED', 'OVERSIZE'])}', '{status}', FALSE, "
            f"'OUTFIT_BOARD_ONLY', '{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
        )
        emit(
            "INSERT INTO try_on_items (id, try_on_request_id, product_id, role, selected_size, selected_color) "
            f"VALUES (gen_random_uuid(), '{tid}'::uuid, '{product.id}'::uuid, "
            f"'{rng.choice(['TOP', 'BOTTOM', 'OUTERWEAR'])}', "
            f"{sql_str(rng.choice(['S', 'M', 'L', 'XL']))}, "
            f"{sql_str(rng.choice(['Đen', 'Trắng', 'Be', 'Navy']))});"
        )
        emit(
            "INSERT INTO analytics_events "
            "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
            f"VALUES (gen_random_uuid(), 'TRY_ON_STARTED', '{u.id}'::uuid, "
            f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
            f"{meta({'kind': 'try_on_start'})}, '{ts(day)}'::timestamp);"
        )

        if succeed:
            emit(
                "INSERT INTO preview_generations "
                "(id, try_on_request_id, preview_type, status, preview_image_url, disclaimer, "
                "preview_source, created_at, updated_at) "
                f"VALUES ('{preview_id}'::uuid, '{tid}'::uuid, 'OUTFIT_BOARD', 'SUCCEEDED', "
                f"{sql_str(product.image_url + f'#seed={SEED_TAG}')}, "
                f"{sql_str('Ảnh minh họa bằng AI, dùng để tham khảo.')}, 'PRODUCT', "
                f"'{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
            )
            emit(
                f"UPDATE try_on_requests SET preview_generation_id = '{preview_id}'::uuid "
                f"WHERE id = '{tid}'::uuid;"
            )
            gen_at = ts(day, hour=rng.randint(9, 21))
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'TRY_ON_GENERATED', '{u.id}'::uuid, "
                f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
                f"{meta({'kind': 'try_on_generated', 'brandIds': [product.brand_id], 'productIds': [product.id]})}, "
                f"'{gen_at}'::timestamp);"
            )
            generated += 1
            save = len(gallery_plan) < TARGET_GALLERY and (
                len({g[0].id for g in gallery_plan}) < TARGET_GALLERY_USERS or rng.random() < 0.55
            )
            if save:
                gallery_plan.append((u, tid, preview_id, product, day, True))
        else:
            emit(
                "INSERT INTO preview_generations "
                "(id, try_on_request_id, preview_type, status, error_message, disclaimer, "
                "preview_source, created_at, updated_at) "
                f"VALUES ('{preview_id}'::uuid, '{tid}'::uuid, 'OUTFIT_BOARD', 'FAILED', "
                f"{sql_str(f'VTON timeout [{SEED_TAG}]')}, "
                f"{sql_str('Ảnh minh họa bằng AI, dùng để tham khảo.')}, 'PRODUCT', "
                f"'{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
            )
        started += 1

    # Ensure enough gallery rows with day variance (esp. last 7d)
    # Prefer distinct users first, then allow multi-photo users.
    if len(gallery_plan) < TARGET_GALLERY:
        # Create extra completed try-ons solely for gallery fill.
        need = TARGET_GALLERY - len(gallery_plan)
        for i in range(need):
            u = users[i % len(users)]
            day = TODAY - timedelta(days=rng.randint(0, 6) if i < TARGET_GALLERY_LAST7 else rng.randint(7, 27))
            day = max(day, u.created)
            tid = str(uuid.uuid4())
            preview_id = str(uuid.uuid4())
            product = rng.choice(products)
            emit(
                "INSERT INTO try_on_requests "
                "(id, user_id, occasion, preferred_fit, status, saved, preview_mode, "
                "preview_generation_id, created_at, updated_at) "
                f"VALUES ('{tid}'::uuid, '{u.id}'::uuid, {sql_str('[' + SEED_TAG + ']')}, "
                f"'REGULAR', 'COMPLETED', TRUE, 'OUTFIT_BOARD_ONLY', NULL, "
                f"'{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
            )
            emit(
                "INSERT INTO try_on_items (id, try_on_request_id, product_id, role, selected_size, selected_color) "
                f"VALUES (gen_random_uuid(), '{tid}'::uuid, '{product.id}'::uuid, 'TOP', 'M', "
                f"{sql_str('Đen')});"
            )
            emit(
                "INSERT INTO preview_generations "
                "(id, try_on_request_id, preview_type, status, preview_image_url, disclaimer, "
                "preview_source, created_at, updated_at) "
                f"VALUES ('{preview_id}'::uuid, '{tid}'::uuid, 'OUTFIT_BOARD', 'SUCCEEDED', "
                f"{sql_str(product.image_url + f'#seed={SEED_TAG}')}, "
                f"{sql_str('Ảnh minh họa bằng AI, dùng để tham khảo.')}, 'PRODUCT', "
                f"'{ts(day)}'::timestamp, '{ts(day)}'::timestamp);"
            )
            emit(
                f"UPDATE try_on_requests SET preview_generation_id = '{preview_id}'::uuid, saved = TRUE "
                f"WHERE id = '{tid}'::uuid;"
            )
            # Light try-on events so monitoring stays coherent when we add gallery-only rows.
            if rng.random() < 0.35:
                emit(
                    "INSERT INTO analytics_events "
                    "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
                    f"VALUES (gen_random_uuid(), 'TRY_ON_STARTED', '{u.id}'::uuid, "
                    f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
                    f"{meta({'kind': 'gallery_fill_start'})}, '{ts(day)}'::timestamp);"
                )
                emit(
                    "INSERT INTO analytics_events "
                    "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
                    f"VALUES (gen_random_uuid(), 'TRY_ON_GENERATED', '{u.id}'::uuid, "
                    f"'{product.brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
                    f"{meta({'kind': 'gallery_fill_gen'})}, '{ts(day)}'::timestamp);"
                )
            gallery_plan.append((u, tid, preview_id, product, day, True))

    # Rebalance last-7d share without round numbers.
    last7_needed = TARGET_GALLERY_LAST7
    for idx, (u, tid, preview_id, product, day, _) in enumerate(gallery_plan):
        if idx < last7_needed:
            day = TODAY - timedelta(days=rng.randint(0, 6))
            # weekend/weekday noise inside last week
            if rng.random() < 0.22:
                day = TODAY - timedelta(days=rng.choice([5, 6]))
        elif (TODAY - day).days < 7:
            day = TODAY - timedelta(days=rng.randint(8, 24))
        day = max(day, u.created)
        gallery_plan[idx] = (u, tid, preview_id, product, day, True)

    # Cap distinct users near target (allow a few multi-photo users).
    by_user: dict[str, list[int]] = {}
    for i, row in enumerate(gallery_plan):
        by_user.setdefault(row[0].id, []).append(i)
    # If too many users, drop some single-photo users beyond target.
    if len(by_user) > TARGET_GALLERY_USERS + 4:
        singles = [uid for uid, idxs in by_user.items() if len(idxs) == 1]
        rng.shuffle(singles)
        drop = set(singles[: max(0, len(by_user) - TARGET_GALLERY_USERS)])
        gallery_plan = [row for row in gallery_plan if row[0].id not in drop]

    for u, tid, preview_id, product, day, _ in gallery_plan[:TARGET_GALLERY + 6]:
        gid = str(uuid.uuid4())
        emit(
            "INSERT INTO outfit_gallery_images "
            "(id, user_id, try_on_request_id, preview_generation_id, image_url, preview_source, "
            "product_ids, created_at) "
            f"VALUES ('{gid}'::uuid, '{u.id}'::uuid, '{tid}'::uuid, '{preview_id}'::uuid, "
            f"{sql_str(product.image_url + f'#seed={SEED_TAG}')}, 'SEED_OVERVIEW', "
            f"{sql_str(product.id)}, '{ts(day)}'::timestamp);"
        )
        emit(
            f"UPDATE try_on_requests SET saved = TRUE WHERE id = '{tid}'::uuid;"
        )

    emit("COMMIT;")
    emit(
        f"""
SELECT
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='RECOMMENDATION_GENERATED') AS consultations,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='TRY_ON_STARTED') AS try_started,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='TRY_ON_GENERATED') AS try_generated,
  ROUND(
    100.0 * (SELECT COUNT(*) FROM analytics_events WHERE event_type='TRY_ON_GENERATED')
    / NULLIF((SELECT COUNT(*) FROM analytics_events WHERE event_type='TRY_ON_STARTED'), 0)
  , 1) AS try_success_pct,
  (SELECT COUNT(*) FROM outfit_gallery_images WHERE deleted_at IS NULL) AS gallery_total,
  (SELECT COUNT(*) FROM outfit_gallery_images
     WHERE deleted_at IS NULL AND created_at >= NOW() - INTERVAL '7 days') AS gallery_7d,
  (SELECT COUNT(DISTINCT user_id) FROM outfit_gallery_images WHERE deleted_at IS NULL) AS gallery_users,
  (SELECT COUNT(*) FROM brands WHERE status='PENDING') AS pending_brands,
  (SELECT COUNT(*) FROM products WHERE status='PENDING_REVIEW') AS pending_products,
  (SELECT COUNT(*) FROM analytics_events WHERE event_type='demo.try_on') AS leftover_demo_try_on;
"""
    )


if __name__ == "__main__":
    main()
