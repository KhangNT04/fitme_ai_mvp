package com.fitme.billing.service;

import com.fitme.common.time.AppClock;
import com.fitme.notification.BillingPendingAlertEmailService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.sql.Timestamp;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.concurrent.atomic.AtomicReference;

/**
 * Warns when Premium or Brand Plus checkouts stay PENDING too long (stuck webhook / PayOS delay).
 */
@Component
@RequiredArgsConstructor
@Slf4j
public class BillingPendingAlertJob {

    private static final Duration PENDING_THRESHOLD = Duration.ofMinutes(30);
    private static final Duration EMAIL_INTERVAL = Duration.ofHours(4);

    private final JdbcTemplate jdbc;
    private final AppClock clock;
    private final BillingPendingAlertEmailService alertEmail;

    private final AtomicReference<Instant> lastEmailAt = new AtomicReference<>();

    @Scheduled(fixedDelay = 15 * 60_000, initialDelay = 90_000)
    public void checkStalePendingOrders() {
        Instant cutoff = clock.now().minus(PENDING_THRESHOLD);
        int consumer = countPendingOlderThan("consumer_billing_orders", cutoff);
        int brand = countPendingOlderThan("brand_billing_orders", cutoff);
        int total = consumer + brand;
        if (total == 0) {
            lastEmailAt.set(null);
            return;
        }
        log.warn("[BILLING] {} checkout(s) still PENDING after 30m (consumer={}, brand={})", total, consumer, brand);
        maybeEmailAdmins(total, consumer, brand, clock.now());
    }

    void maybeEmailAdmins(int total, int consumer, int brand, Instant now) {
        Instant last = lastEmailAt.get();
        if (last != null && Duration.between(last, now).compareTo(EMAIL_INTERVAL) < 0) {
            return;
        }
        if (!lastEmailAt.compareAndSet(last, now)) {
            return;
        }
        List<String> admins = jdbc.queryForList(
                "SELECT email FROM user_accounts WHERE role = 'ADMIN' AND status = 'ACTIVE'", String.class);
        int delivered = alertEmail.sendStalePendingAlert(admins, total, consumer, brand);
        if (delivered > 0) {
            log.warn("[BILLING] Emailed stale-PENDING alert to {}/{} admins", delivered, admins.size());
        }
    }

    private int countPendingOlderThan(String table, Instant cutoff) {
        Integer count = jdbc.queryForObject(
                "SELECT COUNT(*) FROM " + table + " WHERE status = 'PENDING' AND created_at < ?",
                Integer.class,
                Timestamp.from(cutoff));
        return count == null ? 0 : count;
    }
}