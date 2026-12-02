package com.fitme.billing.payos;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.time.Instant;

/**
 * Issues PayOS order codes for every payable flow from the {@code payos_order_code_seq} sequence (V29),
 * so consumer and brand orders never share a code and {@link PayOsWebhookHandler}s cannot both claim one.
 * <p>
 * Codes are kept at or above epoch milliseconds so they stay clear of historically used merchant codes
 * (sequence originally started at {@code 1e12}; PayOS rejects duplicates even when our DB rolled back).
 */
@Component
@RequiredArgsConstructor
public class PayOsOrderCodeGenerator {

    private final JdbcTemplate jdbc;

    public long next() {
        Long code = nextVal();
        long floor = Instant.now().toEpochMilli();
        if (code < floor) {
            jdbc.queryForObject(
                    "SELECT setval('payos_order_code_seq', ?, true)",
                    Long.class,
                    floor);
            code = nextVal();
        }
        return code;
    }

    private Long nextVal() {
        Long code = jdbc.queryForObject("SELECT nextval('payos_order_code_seq')", Long.class);
        if (code == null) {
            throw new IllegalStateException("payos_order_code_seq returned no value");
        }
        return code;
    }

    /** True when PayOS rejected create because that orderCode already exists on the merchant. */
    public static boolean isDuplicateOrderMessage(String message) {
        if (message == null || message.isBlank()) {
            return false;
        }
        String lower = message.toLowerCase();
        return lower.contains("đã tồn tại")
                || lower.contains("da ton tai")
                || lower.contains("already exists")
                || lower.contains("existed");
    }
}
