package com.fitme.billing;

import com.fitme.AbstractIntegrationTest;
import com.fitme.billing.service.ConsumerSubscriptionService;
import com.fitme.common.security.FitMeUserPrincipal;
import com.fitme.common.time.AppClock;
import com.fitme.support.TestDataHelper;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.time.Clock;
import java.time.Instant;
import java.time.temporal.ChronoUnit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;

class ConsumerSubscriptionExpireIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private TestDataHelper testDataHelper;

    @Autowired
    private ConsumerSubscriptionService subscriptionService;

    @Autowired
    private AppClock appClock;

    @Autowired
    private org.springframework.jdbc.core.JdbcTemplate jdbc;

    @AfterEach
    void resetClock() {
        appClock.reset();
    }

    @Test
    void expireSubscriptionsDowngradesExpiredPlans() throws Exception {
        Instant now = Instant.parse("2026-08-01T12:00:00Z");
        appClock.setClock(Clock.fixed(now, AppClock.BUSINESS_ZONE));

        FitMeUserPrincipal user = new FitMeUserPrincipal(testDataHelper.createUser().user());
        FitMeUserPrincipal admin = new FitMeUserPrincipal(testDataHelper.createAdmin().user());

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .patch("/api/v1/admin/users/{userId}/consumer-plan", user.getUserId())
                        .with(user(admin))
                        .contentType(org.springframework.http.MediaType.APPLICATION_JSON)
                        .content("{\"plan\": \"PREMIUM\"}"))
                .andExpect(org.springframework.test.web.servlet.result.MockMvcResultMatchers.status().isOk());

        jdbc.update("""
                UPDATE consumer_subscriptions
                SET expires_at = ?
                WHERE user_id = ?
                """, java.sql.Timestamp.from(now.minus(1, ChronoUnit.DAYS)), user.getUserId());

        int expired = subscriptionService.expireSubscriptions();
        assertThat(expired).isEqualTo(1);

        mockMvc.perform(get("/api/v1/me/entitlement").with(user(user)))
                .andExpect(jsonPath("$.data.plan").value("FREE"));
    }
}