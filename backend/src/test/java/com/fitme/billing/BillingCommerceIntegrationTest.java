package com.fitme.billing;

import com.fasterxml.jackson.databind.JsonNode;
import com.fitme.AbstractIntegrationTest;
import com.fitme.billing.payos.MockPayOsClient;
import com.fitme.billing.payos.PayOsPaymentStatus;
import com.fitme.common.security.FitMeUserPrincipal;
import com.fitme.support.TestDataHelper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class BillingCommerceIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private TestDataHelper testDataHelper;

    @Autowired
    private JdbcTemplate jdbc;

    @Autowired
    private MockPayOsClient payOsClient;

    @Test
    void commerceEndpointsRequireAdmin() throws Exception {
        mockMvc.perform(get("/api/v1/admin/billing/commerce/overview"))
                .andExpect(status().isForbidden());
        mockMvc.perform(post("/api/v1/admin/billing/commerce/orders/CONSUMER/" + UUID.randomUUID() + "/activate"))
                .andExpect(status().isForbidden());
    }

    @Test
    void overviewAndOrdersIncludePremiumAndBrandPlus() throws Exception {
        FitMeUserPrincipal admin = new FitMeUserPrincipal(testDataHelper.createAdmin().user());
        FitMeUserPrincipal user = new FitMeUserPrincipal(testDataHelper.createUser().user());
        var brandCtx = testDataHelper.createBrandOwner();

        long consumerCode = System.nanoTime() % 1_000_000_000L + 8_000_000_000L;
        long brandCode = System.nanoTime() % 1_000_000_000L + 8_100_000_000L;
        UUID consumerOrderId = UUID.randomUUID();
        UUID brandOrderId = UUID.randomUUID();

        jdbc.update("""
                INSERT INTO consumer_billing_orders (id, user_id, plan_id, amount_vnd, status, payos_order_code, paid_at)
                VALUES (?::uuid, ?, ?::uuid, 49000, 'PAID', ?, NOW())
                """, consumerOrderId, user.getUserId(), premiumPlanId(), consumerCode);

        String brandPlanId = jdbc.queryForObject(
                "SELECT id FROM billing_plans WHERE code = 'BRAND_PLUS' LIMIT 1", String.class);
        jdbc.update("""
                INSERT INTO brand_billing_orders
                  (id, brand_id, plan_id, order_code, list_price, discount_percent_applied, amount, status, paid_at)
                VALUES (?::uuid, ?, ?::uuid, ?, 999000, 50, 499500, 'PAID', NOW())
                """, brandOrderId, brandCtx.brand().getId(), brandPlanId, brandCode);

        mockMvc.perform(get("/api/v1/admin/billing/commerce/overview?days=30").with(user(admin)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.consumer.paidTransactions").value(org.hamcrest.Matchers.greaterThanOrEqualTo(1)))
                .andExpect(jsonPath("$.data.brand.paidTransactions").value(org.hamcrest.Matchers.greaterThanOrEqualTo(1)))
                .andExpect(jsonPath("$.data.reconcileMismatches").doesNotExist())
                .andExpect(jsonPath("$.data.totalLiveRevenueVnd").value(org.hamcrest.Matchers.greaterThanOrEqualTo(548500)));

        String ordersJson = mockMvc.perform(get("/api/v1/admin/billing/commerce/orders?days=30").with(user(admin)))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        JsonNode orders = objectMapper.readTree(ordersJson).get("data");
        assertThat(orders).anyMatch(n -> consumerCode == n.get("payosOrderCode").asLong()
                && "CONSUMER".equals(n.get("audience").asText()));
        assertThat(orders).anyMatch(n -> brandCode == n.get("payosOrderCode").asLong()
                && "BRAND".equals(n.get("audience").asText()));
    }

    @Test
    void activateMarksPendingConsumerOrderPaidWhenPayOsPaid() throws Exception {
        FitMeUserPrincipal admin = new FitMeUserPrincipal(testDataHelper.createAdmin().user());
        FitMeUserPrincipal user = new FitMeUserPrincipal(testDataHelper.createUser().user());
        long orderCode = System.nanoTime() % 1_000_000_000L + 8_200_000_000L;
        UUID orderId = UUID.randomUUID();

        jdbc.update("""
                INSERT INTO consumer_billing_orders (id, user_id, plan_id, amount_vnd, status, payos_order_code)
                VALUES (?::uuid, ?, ?::uuid, 49000, 'PENDING', ?)
                """, orderId, user.getUserId(), premiumPlanId(), orderCode);
        payOsClient.setMockPaymentStatus(orderCode, new PayOsPaymentStatus("PAID", 49_000L, true));

        mockMvc.perform(post("/api/v1/admin/billing/commerce/orders/CONSUMER/{id}/activate", orderId)
                        .with(user(admin)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value("PAID"));

        assertThat(jdbc.queryForObject(
                "SELECT status FROM consumer_billing_orders WHERE id = ?", String.class, orderId))
                .isEqualTo("PAID");
        assertThat(jdbc.queryForObject(
                "SELECT COUNT(*) FROM consumer_subscriptions WHERE user_id = ? AND status = 'ACTIVE'",
                Long.class, user.getUserId())).isGreaterThanOrEqualTo(1L);
    }

    @Test
    void activateMarksPendingBrandOrderPaidWhenPayOsPaid() throws Exception {
        FitMeUserPrincipal admin = new FitMeUserPrincipal(testDataHelper.createAdmin().user());
        var brandCtx = testDataHelper.createBrandOwner();
        long orderCode = System.nanoTime() % 1_000_000_000L + 8_300_000_000L;
        UUID orderId = UUID.randomUUID();
        String brandPlanId = jdbc.queryForObject(
                "SELECT id FROM billing_plans WHERE code = 'BRAND_PLUS' LIMIT 1", String.class);

        jdbc.update("""
                INSERT INTO brand_billing_orders
                  (id, brand_id, plan_id, order_code, list_price, discount_percent_applied, amount, status)
                VALUES (?::uuid, ?, ?::uuid, ?, 999000, 0, 999000, 'PENDING')
                """, orderId, brandCtx.brand().getId(), brandPlanId, orderCode);
        payOsClient.setMockPaymentStatus(orderCode, new PayOsPaymentStatus("PAID", 999_000L, true));

        mockMvc.perform(post("/api/v1/admin/billing/commerce/orders/BRAND/{id}/activate", orderId)
                        .with(user(admin)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value("PAID"));

        assertThat(jdbc.queryForObject(
                "SELECT status FROM brand_billing_orders WHERE id = ?", String.class, orderId))
                .isEqualTo("PAID");
    }

    @Test
    void activateRejectsWhenPayOsNotPaid() throws Exception {
        FitMeUserPrincipal admin = new FitMeUserPrincipal(testDataHelper.createAdmin().user());
        FitMeUserPrincipal user = new FitMeUserPrincipal(testDataHelper.createUser().user());
        long orderCode = System.nanoTime() % 1_000_000_000L + 8_400_000_000L;
        UUID orderId = UUID.randomUUID();

        jdbc.update("""
                INSERT INTO consumer_billing_orders (id, user_id, plan_id, amount_vnd, status, payos_order_code)
                VALUES (?::uuid, ?, ?::uuid, 49000, 'PENDING', ?)
                """, orderId, user.getUserId(), premiumPlanId(), orderCode);
        payOsClient.setMockPaymentStatus(orderCode, new PayOsPaymentStatus("PENDING", 49_000L, false));

        mockMvc.perform(post("/api/v1/admin/billing/commerce/orders/CONSUMER/{id}/activate", orderId)
                        .with(user(admin)))
                .andExpect(status().isBadRequest());

        assertThat(jdbc.queryForObject(
                "SELECT status FROM consumer_billing_orders WHERE id = ?", String.class, orderId))
                .isEqualTo("PENDING");
    }

    private String premiumPlanId() throws Exception {
        String json = mockMvc.perform(get("/api/v1/plans"))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        for (JsonNode plan : objectMapper.readTree(json).get("data")) {
            if ("PREMIUM_MONTHLY".equals(plan.get("code").asText())) {
                return plan.get("id").asText();
            }
        }
        throw new AssertionError("PREMIUM_MONTHLY plan missing");
    }
}
