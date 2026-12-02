package com.fitme.billing.payos;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.Locale;

/**
 * Issues PayOS order codes for every payable flow from the {@code payos_order_code_seq} sequence (V29),
 * so consumer and brand orders never share a code and {@link PayOsWebhookHandler}s cannot both claim one.
 * <p>
 * Historical merchant collisions are avoided by the one-time floor in V48 (and checkout retry when PayOS
 * still reports a duplicate). Do not re-floor to {@code Instant.now()} on every call — that races under
 * concurrency and fights a +1 sequence.
 */
@Component
@RequiredArgsConstructor
public class PayOsOrderCodeGenerator {

    private final JdbcTemplate jdbc;

    public long next() {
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
        String lower = message.toLowerCase(Locale.ROOT);
        return lower.contains("đã tồn tại")
                || lower.contains("da ton tai")
                || lower.contains("already exists")
                || lower.contains("order code already exist");
    }
}
