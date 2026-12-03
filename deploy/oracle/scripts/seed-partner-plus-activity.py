#!/usr/bin/env python3
"""Seed coherent Brand Plus engagement for the 4 main partner shops.

Partners (by brand name): XIII Elements, HOWS, Mental Lab, GODMOTHER.

Makes each partner look like a real Plus customer:
  - ACTIVE brand_subscriptions (+ realistic paid order history)
  - PRODUCT_VIEWED / RECOMMENDATION / TRY_ON_* / BUY_CLICKED analytics
  - try_on_requests + try_on_items (drives brand dashboard tryOnAttempts)
  - buy_click_events + brand_leads (+ some confirmed sold)
  - light likes / compares for demand insights

Numbers are imperfect on purpose (market-ish CTR / try→buy / sold rates).

Usage:
  python3 deploy/oracle/scripts/seed-partner-plus-activity.py \\
      /tmp/overview-users.csv /tmp/overview-products.csv > /tmp/partner-plus.sql

Or: ./deploy/oracle/scripts/apply-partner-plus-activity.sh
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

SEED = 20261203
rng = random.Random(SEED)
TODAY = date.today()
SEED_TAG = "partner-plus-v1"
SOURCE_PAGE = f"/discover#{SEED_TAG}"
SEED_NS = uuid.uuid5(uuid.NAMESPACE_DNS, f"fitme.{SEED_TAG}")

# Targets per partner (30d-ish window; Mental Lab / GODMOTHER get full stack;
# XIII / HOWS get a Dec top-up so Plus period is not empty).
BRAND_TARGETS = {
    "xiii": {
        "names": ("xiii",),
        "views": 38,
        "recs": 14,
        "try": 16,
        "try_success": 0.84,
        "buy": 9,
        "lead_rate": 0.72,
        "sold_rate": 0.28,
        "likes": 11,
        "dislikes": 3,
        "size_cmp": 5,
        "color_cmp": 6,
        "window_days": 8,  # recent Plus window top-up
        "plus_start": date(2026, 11, 5),
        "plus_end": date(2027, 1, 4),
        "renew": True,
    },
    "hows": {
        "names": ("hows",),
        "views": 55,
        "recs": 18,
        "try": 22,
        "try_success": 0.86,
        "buy": 12,
        "lead_rate": 0.70,
        "sold_rate": 0.25,
        "likes": 14,
        "dislikes": 5,
        "size_cmp": 7,
        "color_cmp": 8,
        "window_days": 8,
        "plus_start": date(2026, 11, 5),
        "plus_end": date(2027, 1, 4),
        "renew": True,
    },
    "mental": {
        "names": ("mental lab", "mentallab"),
        "views": 108,
        "recs": 36,
        "try": 41,
        "try_success": 0.83,
        "buy": 15,
        "lead_rate": 0.68,
        "sold_rate": 0.22,
        "likes": 24,
        "dislikes": 8,
        "size_cmp": 12,
        "color_cmp": 14,
        "window_days": 28,
        "plus_start": date(2026, 12, 3),
        "plus_end": date(2027, 1, 2),
        "renew": False,
    },
    "godmother": {
        "names": ("godmother",),
        "views": 58,
        "recs": 19,
        "try": 18,
        "try_success": 0.81,
        "buy": 7,
        "lead_rate": 0.65,
        "sold_rate": 0.20,
        "likes": 13,
        "dislikes": 4,
        "size_cmp": 6,
        "color_cmp": 7,
        "window_days": 24,
        "plus_start": date(2026, 12, 3),
        "plus_end": date(2027, 1, 2),
        "renew": False,
    },
}


@dataclass
class User:
    id: str
    created: date


@dataclass
class Product:
    id: str
    brand_id: str
    brand_name: str
    name: str
    image_url: str
    purchase_url: str
    partner: str | None


def seed_uuid(*parts: object) -> str:
    key = "|".join(str(p) for p in parts)
    return str(uuid.uuid5(SEED_NS, key))


def sql_str(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("'", "''") + "'"


def sql_uuid(value: str | None) -> str:
    if not value:
        return "NULL"
    return f"'{value}'::uuid"


def ts(day: date, hour: int | None = None, minute: int | None = None) -> str:
    h = rng.randint(8, 22) if hour is None else hour
    m = rng.randint(0, 59) if minute is None else minute
    s = rng.randint(0, 59)
    dt = datetime(day.year, day.month, day.day, h, m, s, tzinfo=TZ)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def meta(extra: dict | None = None) -> str:
    payload = {"seed": SEED_TAG}
    if extra:
        payload.update(extra)
    return sql_str(json.dumps(payload, ensure_ascii=False))


def classify_partner(brand_name: str) -> str | None:
    n = (brand_name or "").strip().lower()
    if "xiii" in n or "13 elements" in n:
        return "xiii"
    if n == "hows" or n.startswith("hows ") or "hows®" in n:
        return "hows"
    if "mental" in n:
        return "mental"
    if "godmother" in n:
        return "godmother"
    return None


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
            try:
                created = date.fromisoformat(parts[1].strip()[:10])
            except ValueError:
                created = TODAY - timedelta(days=rng.randint(10, 50))
            rows.append(User(id=parts[0].strip(), created=created))
    if len(rows) < 20:
        raise SystemExit("need ≥20 users")
    return rows


def load_products(path: Path) -> list[Product]:
    rows: list[Product] = []
    with path.open(encoding="utf-8", newline="") as f:
        for parts in csv.reader(f, delimiter="|"):
            if len(parts) < 4:
                continue
            brand_name = parts[2].strip()
            rows.append(
                Product(
                    id=parts[0].strip(),
                    brand_id=parts[1].strip(),
                    brand_name=brand_name,
                    name=parts[3].strip(),
                    image_url=parts[4].strip() if len(parts) > 4 else "",
                    purchase_url=parts[5].strip() if len(parts) > 5 else f"https://shop.example/{parts[0][:8]}",
                    partner=classify_partner(brand_name),
                )
            )
    if not rows:
        raise SystemExit("no products")
    return rows


def emit(line: str = "") -> None:
    sys.stdout.write(line + "\n")


def pick_day(window_days: int, user: User) -> date:
    start = max(user.created, TODAY - timedelta(days=window_days - 1))
    if start > TODAY:
        start = TODAY
    span = (TODAY - start).days
    # Soft weekday bias + noise (Fri up, Sun down) without perfect curves.
    weights = []
    days = []
    for i in range(span + 1):
        d = start + timedelta(days=i)
        w = 1.0
        if d.weekday() == 4:
            w = 1.25
        elif d.weekday() == 6:
            w = 0.75
        # Recent days slightly heavier for “Plus đang chạy”.
        age = (TODAY - d).days
        w *= 1.0 + max(0, (10 - age)) * 0.04
        w *= 0.85 + rng.random() * 0.35
        days.append(d)
        weights.append(w)
    return rng.choices(days, weights=weights, k=1)[0]


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: seed-partner-plus-activity.py users.csv products.csv")
    users = load_users(Path(sys.argv[1]))
    products = load_products(Path(sys.argv[2]))
    by_partner: dict[str, list[Product]] = {k: [] for k in BRAND_TARGETS}
    for p in products:
        if p.partner and p.partner in by_partner:
            by_partner[p.partner].append(p)

    missing = [k for k, v in by_partner.items() if not v]
    if missing:
        raise SystemExit(f"missing partner products: {missing}")

    emit("-- FitMe partner Brand Plus activity seed (idempotent)")
    emit(f"-- tag={SEED_TAG} generated={datetime.now(tz=TZ).isoformat()} today={TODAY.isoformat()}")
    for key, items in by_partner.items():
        emit(f"-- {key}: skus={len(items)} brand_id={items[0].brand_id}")
    emit("BEGIN;")

    # --- wipe previous cohort
    emit(f"DELETE FROM brand_leads WHERE buy_click_event_id IN (")
    emit(f"  SELECT id FROM buy_click_events WHERE source_page = {sql_str(SOURCE_PAGE)}")
    emit(");")
    emit(f"DELETE FROM buy_click_events WHERE source_page = {sql_str(SOURCE_PAGE)};")
    emit(
        "DELETE FROM analytics_events WHERE metadata->>'seed' = "
        + sql_str(SEED_TAG)
        + ";"
    )
    # Deterministic try-on UUID namespace
    emit(
        "DELETE FROM try_on_items WHERE try_on_request_id IN ("
        "  SELECT id FROM try_on_requests WHERE id IN ("
        + ", ".join(f"'{seed_uuid('try', i)}'::uuid" for i in range(400))
        + "));"
    )
    emit(
        "DELETE FROM try_on_requests WHERE id IN ("
        + ", ".join(f"'{seed_uuid('try', i)}'::uuid" for i in range(400))
        + ");"
    )
    emit(
        "DELETE FROM brand_billing_orders WHERE payos_payment_link_id LIKE "
        + sql_str(f"seed:{SEED_TAG}:%")
        + ";"
    )

    # Prefer older users for engagement weight
    weighted_users = sorted(users, key=lambda u: u.created)
    user_weights = [1.0 + max(0, (TODAY - u.created).days) / 40.0 for u in weighted_users]

    def pick_user() -> User:
        return rng.choices(weighted_users, weights=user_weights, k=1)[0]

    try_idx = 0
    plan_code_sql = "(SELECT id FROM billing_plans WHERE code = 'BRAND_PLUS' LIMIT 1)"

    for key, cfg in BRAND_TARGETS.items():
        pool = by_partner[key]
        brand_id = pool[0].brand_id
        brand_label = pool[0].brand_name
        emit(f"-- === {brand_label} ({key}) ===")

        # Subscription: ACTIVE with market-realistic window
        start = cfg["plus_start"]
        end = cfg["plus_end"]
        order_now_id = seed_uuid("order", key, "current")
        # Amount: list 999000, some with 0% some with soft promo 10–20% (not all 50%).
        if key in ("xiii", "hows"):
            # Established partners: first month promo 15%, renew full price-ish with small loyalty 5%
            first_amt, first_disc = 849150, 15  # ~15% off
            renew_amt, renew_disc = 949050, 5
        else:
            # New Plus: soft launch voucher ~20%
            first_amt, first_disc = 799200, 20
            renew_amt, renew_disc = first_amt, first_disc

        emit(
            "INSERT INTO brand_billing_orders "
            "(id, brand_id, plan_id, order_code, list_price, discount_percent_applied, amount, "
            "status, payos_payment_link_id, paid_at, created_at, updated_at) "
            f"VALUES ('{order_now_id}'::uuid, '{brand_id}'::uuid, {plan_code_sql}, "
            f"nextval('payos_order_code_seq'), 999000, {first_disc if not cfg['renew'] else renew_disc}, "
            f"{first_amt if not cfg['renew'] else renew_amt}, 'PAID', "
            f"{sql_str(f'seed:{SEED_TAG}:{key}:current')}, "
            f"'{ts(start if not cfg['renew'] else date(2026, 12, 2))}'::timestamptz, "
            f"'{ts(start if not cfg['renew'] else date(2026, 12, 2))}'::timestamptz, "
            f"'{ts(start if not cfg['renew'] else date(2026, 12, 2))}'::timestamptz) "
            "ON CONFLICT (id) DO NOTHING;"
        )

        if cfg["renew"]:
            order_prev_id = seed_uuid("order", key, "prev")
            prev_day = start
            emit(
                "INSERT INTO brand_billing_orders "
                "(id, brand_id, plan_id, order_code, list_price, discount_percent_applied, amount, "
                "status, payos_payment_link_id, paid_at, created_at, updated_at) "
                f"VALUES ('{order_prev_id}'::uuid, '{brand_id}'::uuid, {plan_code_sql}, "
                f"nextval('payos_order_code_seq'), 999000, {first_disc}, {first_amt}, 'PAID', "
                f"{sql_str(f'seed:{SEED_TAG}:{key}:prev')}, "
                f"'{ts(prev_day)}'::timestamptz, '{ts(prev_day)}'::timestamptz, "
                f"'{ts(prev_day)}'::timestamptz) "
                "ON CONFLICT (id) DO NOTHING;"
            )
            last_order = order_now_id
        else:
            last_order = order_now_id

        emit(
            "INSERT INTO brand_subscriptions "
            "(id, brand_id, plan_id, status, starts_at, ends_at, last_order_id, created_at, updated_at) "
            f"VALUES ('{seed_uuid('sub', key)}'::uuid, '{brand_id}'::uuid, {plan_code_sql}, "
            f"'ACTIVE', '{start.isoformat()} 03:00:00+00', '{end.isoformat()} 03:00:00+00', "
            f"'{last_order}'::uuid, NOW(), NOW()) "
            "ON CONFLICT (brand_id) DO UPDATE SET "
            "status = 'ACTIVE', "
            f"starts_at = EXCLUDED.starts_at, "
            f"ends_at = EXCLUDED.ends_at, "
            "last_order_id = EXCLUDED.last_order_id, "
            "plan_id = EXCLUDED.plan_id, "
            "updated_at = NOW();"
        )

        # --- product views
        for i in range(cfg["views"]):
            u = pick_user()
            product = rng.choice(pool)
            day = pick_day(cfg["window_days"], u)
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'PRODUCT_VIEWED', '{u.id}'::uuid, "
                f"'{brand_id}'::uuid, '{product.id}'::uuid, {meta({'kind': 'view'})}, "
                f"'{ts(day)}'::timestamp);"
            )

        # --- recommendations
        for i in range(cfg["recs"]):
            u = pick_user()
            product = rng.choice(pool)
            day = pick_day(cfg["window_days"], u)
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'RECOMMENDATION_GENERATED', '{u.id}'::uuid, "
                f"'{brand_id}'::uuid, '{product.id}'::uuid, {meta({'kind': 'rec'})}, "
                f"'{ts(day)}'::timestamp);"
            )

        # --- likes / dislikes / compares
        for i in range(cfg["likes"]):
            u = pick_user()
            product = rng.choice(pool)
            day = pick_day(cfg["window_days"], u)
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'OUTFIT_LIKED', '{u.id}'::uuid, "
                f"'{brand_id}'::uuid, '{product.id}'::uuid, {meta({'kind': 'like'})}, "
                f"'{ts(day)}'::timestamp);"
            )
        for i in range(cfg["dislikes"]):
            u = pick_user()
            product = rng.choice(pool)
            day = pick_day(cfg["window_days"], u)
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'OUTFIT_DISLIKED', '{u.id}'::uuid, "
                f"'{brand_id}'::uuid, '{product.id}'::uuid, {meta({'kind': 'dislike'})}, "
                f"'{ts(day)}'::timestamp);"
            )
        for i in range(cfg["size_cmp"]):
            u = pick_user()
            product = rng.choice(pool)
            day = pick_day(cfg["window_days"], u)
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'SIZE_COMPARED', '{u.id}'::uuid, "
                f"'{brand_id}'::uuid, '{product.id}'::uuid, "
                f"{meta({'kind': 'size', 'size': rng.choice(['S', 'M', 'L'])})}, "
                f"'{ts(day)}'::timestamp);"
            )
        for i in range(cfg["color_cmp"]):
            u = pick_user()
            product = rng.choice(pool)
            day = pick_day(cfg["window_days"], u)
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'COLOR_COMPARED', '{u.id}'::uuid, "
                f"'{brand_id}'::uuid, '{product.id}'::uuid, "
                f"{meta({'kind': 'color', 'color': rng.choice(['Đen', 'Trắng', 'Be'])})}, "
                f"'{ts(day)}'::timestamp);"
            )

        # --- try-ons (requests/items + analytics)
        success_n = int(round(cfg["try"] * cfg["try_success"]))
        for i in range(cfg["try"]):
            if try_idx >= 400:
                raise SystemExit("try-on UUID pool exhausted")
            u = pick_user()
            product = rng.choice(pool)
            day = pick_day(cfg["window_days"], u)
            tid = seed_uuid("try", try_idx)
            try_idx += 1
            ok = i < success_n
            status = "COMPLETED" if ok else "FAILED"
            occasion = rng.choice(["Đi cafe", "Đi học", "Cuối tuần", "Đi làm", "Dạo phố"])
            brand_ids = [brand_id]
            product_ids = [product.id]
            # Occasional multi-brand try with another partner
            if rng.random() < 0.18:
                other_key = rng.choice([k for k in by_partner if k != key])
                other_p = rng.choice(by_partner[other_key])
                brand_ids.append(other_p.brand_id)
                product_ids.append(other_p.id)

            emit(
                "INSERT INTO try_on_requests "
                "(id, user_id, occasion, preferred_fit, status, saved, preview_mode, created_at, updated_at) "
                f"VALUES ('{tid}'::uuid, '{u.id}'::uuid, {sql_str(occasion)}, "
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
            if len(product_ids) > 1:
                emit(
                    "INSERT INTO try_on_items (id, try_on_request_id, product_id, role, selected_size, selected_color) "
                    f"VALUES (gen_random_uuid(), '{tid}'::uuid, '{product_ids[1]}'::uuid, "
                    f"'{rng.choice(['TOP', 'BOTTOM', 'ACCESSORY'])}', "
                    f"{sql_str(rng.choice(['S', 'M', 'L']))}, "
                    f"{sql_str(rng.choice(['Đen', 'Trắng']))});"
                )

            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'TRY_ON_STARTED', '{u.id}'::uuid, "
                f"'{brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
                f"{meta({'kind': 'try_start'})}, '{ts(day)}'::timestamp);"
            )
            if ok:
                emit(
                    "INSERT INTO analytics_events "
                    "(id, event_type, user_id, brand_id, product_id, try_on_request_id, metadata, created_at) "
                    f"VALUES (gen_random_uuid(), 'TRY_ON_GENERATED', '{u.id}'::uuid, "
                    f"'{brand_id}'::uuid, '{product.id}'::uuid, '{tid}'::uuid, "
                    f"{meta({'kind': 'try_gen', 'brandIds': brand_ids, 'productIds': product_ids})}, "
                    f"'{ts(day)}'::timestamp);"
                )

        # --- buy clicks + leads
        for i in range(cfg["buy"]):
            u = pick_user()
            product = rng.choice(pool)
            day = pick_day(cfg["window_days"], u)
            click_id = seed_uuid("click", key, i)
            size = rng.choice(["S", "M", "L", "XL", None])
            color = rng.choice(["Đen", "Trắng", "Be", "Xám", None])
            confirmed = rng.random() < cfg["sold_rate"]
            confirmed_at = f"'{ts(day)}'::timestamp" if confirmed else "NULL"
            emit(
                "INSERT INTO buy_click_events "
                "(id, user_id, product_id, selected_size, selected_color, source_page, purchase_url, "
                "channel, created_at, purchased_confirmed, purchased_confirmed_at) "
                f"VALUES ('{click_id}'::uuid, '{u.id}'::uuid, '{product.id}'::uuid, "
                f"{sql_str(size)}, {sql_str(color)}, {sql_str(SOURCE_PAGE)}, "
                f"{sql_str(product.purchase_url or 'https://shop.example')}, 'WEB', "
                f"'{ts(day)}'::timestamp, {'TRUE' if confirmed else 'FALSE'}, {confirmed_at});"
            )
            emit(
                "INSERT INTO analytics_events "
                "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
                f"VALUES (gen_random_uuid(), 'BUY_CLICKED', '{u.id}'::uuid, "
                f"'{brand_id}'::uuid, '{product.id}'::uuid, {meta({'kind': 'buy'})}, "
                f"'{ts(day)}'::timestamp);"
            )
            if rng.random() < 0.90:
                emit(
                    "INSERT INTO analytics_events "
                    "(id, event_type, user_id, brand_id, product_id, metadata, created_at) "
                    f"VALUES (gen_random_uuid(), 'REDIRECT_CLICK', '{u.id}'::uuid, "
                    f"'{brand_id}'::uuid, '{product.id}'::uuid, {meta({'kind': 'redirect'})}, "
                    f"'{ts(day)}'::timestamp);"
                )

            if rng.random() < cfg["lead_rate"]:
                emit(
                    "INSERT INTO consent_records (id, user_id, consent_type, consent_version, accepted, created_at) "
                    f"SELECT gen_random_uuid(), '{u.id}'::uuid, 'BRAND_LEAD_SHARING', '2026-01', TRUE, "
                    f"'{ts(u.created)}'::timestamp "
                    f"WHERE NOT EXISTS ("
                    f"  SELECT 1 FROM consent_records "
                    f"  WHERE user_id = '{u.id}'::uuid AND consent_type = 'BRAND_LEAD_SHARING' AND accepted = TRUE"
                    f");"
                )
                sold_sql = f"'{ts(day)}'::timestamptz" if confirmed else "NULL"
                emit(
                    "INSERT INTO brand_leads "
                    "(id, brand_id, product_id, user_id, buy_click_event_id, size, color, "
                    "created_at, lead_date, confirmed_sold_at) "
                    f"VALUES (gen_random_uuid(), '{brand_id}'::uuid, '{product.id}'::uuid, "
                    f"'{u.id}'::uuid, '{click_id}'::uuid, {sql_str(size)}, {sql_str(color)}, "
                    f"'{ts(day)}'::timestamptz, '{day.isoformat()}', {sold_sql}) "
                    "ON CONFLICT DO NOTHING;"
                )

    emit("COMMIT;")
    emit("-- verification")
    emit(
        """
SELECT b.name,
       s.status AS plus,
       s.starts_at::date AS plus_from,
       s.ends_at::date AS plus_to,
       (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id = b.id AND e.event_type = 'PRODUCT_VIEWED'
          AND e.metadata->>'seed' = 'partner-plus-v1') AS seed_views,
       (SELECT COUNT(*) FROM analytics_events e WHERE e.brand_id = b.id AND e.event_type = 'BUY_CLICKED'
          AND e.metadata->>'seed' = 'partner-plus-v1') AS seed_buys,
       (SELECT COUNT(*) FROM brand_leads l
          JOIN buy_click_events c ON c.id = l.buy_click_event_id
         WHERE l.brand_id = b.id AND c.source_page LIKE '%partner-plus-v1%') AS seed_leads,
       (SELECT COUNT(*) FROM brand_leads l
          JOIN buy_click_events c ON c.id = l.buy_click_event_id
         WHERE l.brand_id = b.id AND c.source_page LIKE '%partner-plus-v1%'
           AND l.confirmed_sold_at IS NOT NULL) AS seed_sold
FROM brands b
JOIN brand_subscriptions s ON s.brand_id = b.id
WHERE b.name IN ('XIII Elements', 'HOWS', 'Mental Lab', 'GODMOTHER')
ORDER BY b.name;
"""
    )


if __name__ == "__main__":
    main()
