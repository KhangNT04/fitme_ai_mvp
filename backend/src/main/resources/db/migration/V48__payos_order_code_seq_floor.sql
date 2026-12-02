-- PayOS orderCode must be unique per merchant. Sequence started at 1e12 (V29); rolled-back
-- checkouts still advance nextval, and those codes can already exist on the live PayOS channel
-- from earlier tests/envs that shared credentials. Jump the sequence to at least epoch-ms so
-- new links never collide with that historical block.
SELECT setval(
    'payos_order_code_seq',
    GREATEST(
        (EXTRACT(EPOCH FROM clock_timestamp()) * 1000)::bigint,
        (SELECT last_value FROM payos_order_code_seq)
    ),
    true
);
