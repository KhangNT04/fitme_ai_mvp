package com.fitme.billing;

import com.fitme.AbstractIntegrationTest;
import com.fitme.billing.service.BillingPendingAlertJob;
import com.fitme.common.security.FitMeUserPrincipal;
import com.fitme.common.time.AppClock;
import com.fitme.notification.BillingPendingAlertEmailService;
import com.fitme.support.TestDataHelper;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.mock.mockito.MockBean;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Instant;
import java.time.temporal.ChronoUnit;

import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

class BillingPendingAlertIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private TestDataHelper testDataHelper;

    @Autowired
    private org.springframework.jdbc.core.JdbcTemplate jdbc;

    @Autowired
    private BillingPendingAlertJob alertJob;

    @Autowired
    private AppClock appClock;

    @MockBean
    private BillingPendingAlertEmailService alertEmail;

    @AfterEach
    void resetClock() {
        appClock.reset();
    }

    @Test
    void stalePendingOrdersAreCounted() throws Exception {
        Instant now = Instant.parse("2026-06-15T10:00:00Z");
        appClock.setClock(Clock.fixed(now, AppClock.BUSINESS_ZONE));

        FitMeUserPrincipal user = new FitMeUserPrincipal(testDataHelper.createUser().user());
        String planId = jdbc.queryForObject(
                "SELECT id FROM billing_plans WHERE code = 'PREMIUM_MONTHLY' LIMIT 1", String.class);
        long staleCode = 6_500_000_001L;
        long freshCode = 6_500_000_002L;

        jdbc.update("""
                INSERT INTO consumer_billing_orders (user_id, plan_id, amount_vnd, status, payos_order_code, created_at)
                VALUES (?, ?::uuid, 49000, 'PENDING', ?, ?)
                """, user.getUserId(), planId, staleCode, Timestamp.from(now.minus(45, ChronoUnit.MINUTES)));
        jdbc.update("""
                INSERT INTO consumer_billing_orders (user_id, plan_id, amount_vnd, status, payos_order_code, created_at)
                VALUES (?, ?::uuid, 49000, 'PENDING', ?, ?)
                """, user.getUserId(), planId, freshCode, Timestamp.from(now.minus(10, ChronoUnit.MINUTES)));

        testDataHelper.createAdmin();
        alertJob.checkStalePendingOrders();

        verify(alertEmail, times(1)).sendStalePendingAlert(
                argThat(emails -> !emails.isEmpty()), eq(1), eq(1), eq(0));
    }
}