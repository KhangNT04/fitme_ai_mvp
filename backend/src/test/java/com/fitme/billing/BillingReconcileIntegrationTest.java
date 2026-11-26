package com.fitme.billing;

import com.fasterxml.jackson.databind.JsonNode;
import com.fitme.AbstractIntegrationTest;
import com.fitme.billing.payos.MockPayOsClient;
import com.fitme.billing.payos.PayOsPaymentStatus;
import com.fitme.common.security.FitMeUserPrincipal;
import com.fitme.support.TestDataHelper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class BillingReconcileIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private TestDataHelper testDataHelper;

    @Autowired
    private org.springframework.jdbc.core.JdbcTemplate jdbc;

    @Autowired
    private MockPayOsClient payOsClient;

    @Test
    void reconcileRequiresAdmin() throws Exception {
        mockMvc.perform(get("/api/v1/admin/billing/reconcile"))
                .andExpect(status().isForbidden());
    }

    @Test
    void reconcileDetectsPayOsPaidWhileDatabasePending() throws Exception {
        FitMeUserPrincipal admin = new FitMeUserPrincipal(testDataHelper.createAdmin().user());
        FitMeUserPrincipal user = new FitMeUserPrincipal(testDataHelper.createUser().user());
        String planId = premiumPlanId();
        long orderCode = System.nanoTime() % 1_000_000_000L + 7_000_000_000L;
        UUID orderId = UUID.randomUUID();

        jdbc.update("""
                INSERT INTO consumer_billing_orders (id, user_id, plan_id, amount_vnd, status, payos_order_code)
                VALUES (?::uuid, ?, ?::uuid, 49000, 'PENDING', ?)
                """, orderId, user.getUserId(), planId, orderCode);

        payOsClient.setMockPaymentStatus(orderCode, new PayOsPaymentStatus("PAID", 49_000L, true));

        mockMvc.perform(get("/api/v1/admin/billing/reconcile?days=7").with(user(admin)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[?(@.payosOrderCode == %d)].matchKind".formatted(orderCode))
                        .value("PAYOS_PAID_DB_NOT_ACTIVATED"));
    }

    @Test
    void reconcileIncludesBrandPlusOrders() throws Exception {
        FitMeUserPrincipal admin = new FitMeUserPrincipal(testDataHelper.createAdmin().user());
        var brandCtx = testDataHelper.createBrandOwner();
        String planId = jdbc.queryForObject(
                "SELECT id FROM billing_plans WHERE code = 'BRAND_PLUS' LIMIT 1", String.class);
        long orderCode = System.nanoTime() % 1_000_000_000L + 7_100_000_000L;
        UUID orderId = UUID.randomUUID();

        jdbc.update("""
                INSERT INTO brand_billing_orders (id, brand_id, plan_id, order_code, list_price, discount_percent_applied, amount, status, paid_at)
                VALUES (?::uuid, ?, ?::uuid, ?, 99000, 0, 99000, 'PAID', NOW())
                """, orderId, brandCtx.brand().getId(), planId, orderCode);

        payOsClient.setMockPaymentStatus(orderCode, new PayOsPaymentStatus("PAID", 99_000L, true));

        String json = mockMvc.perform(get("/api/v1/admin/billing/reconcile?days=7").with(user(admin)))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();

        JsonNode rows = objectMapper.readTree(json).get("data");
        assertThat(rows).anyMatch(node -> orderCode == node.get("payosOrderCode").asLong()
                && "BRAND".equals(node.get("orderType").asText())
                && "MATCH".equals(node.get("matchKind").asText()));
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