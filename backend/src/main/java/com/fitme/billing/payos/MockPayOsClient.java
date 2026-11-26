package com.fitme.billing.payos;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fitme.common.enums.BillingOrderStatus;
import com.fitme.common.exception.BusinessException;
import lombok.RequiredArgsConstructor;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

@Component
@ConditionalOnProperty(name = "fitme.payos.mock", havingValue = "true", matchIfMissing = true)
@RequiredArgsConstructor
public class MockPayOsClient implements PayOsClient {

    private final ObjectMapper objectMapper;
    private final Map<Long, PayOsPaymentStatus> payments = new ConcurrentHashMap<>();

    @Override
    public PayOsPaymentLink createPaymentLink(long orderCode, long amountVnd, String description,
                                              String returnUrl, String cancelUrl) {
        String base = returnUrl;
        String separator = base.contains("?") ? "&" : "?";
        return PayOsPaymentLink.builder()
                .paymentLinkId("mock-" + orderCode)
                .checkoutUrl(base + separator + "orderCode=" + orderCode + "&mock=1")
                .build();
    }

    @Override
    public Optional<PayOsPaymentStatus> getPaymentByOrderCode(long orderCode) {
        return Optional.ofNullable(payments.get(orderCode));
    }

    /** Tests and reconcile can pin a PayOS-side status that diverges from the database. */
    public void setMockPaymentStatus(long orderCode, PayOsPaymentStatus status) {
        payments.put(orderCode, status);
    }

    @Override
    public PayOsWebhookEvent verifyAndParseWebhook(String rawWebhookBody) {
        try {
            JsonNode root = objectMapper.readTree(rawWebhookBody);
            JsonNode node = root.has("data") && root.get("data").has("orderCode") ? root.get("data") : root;
            if (node.has("orderCode")) {
                boolean paid = !node.has("code") || PayOsWebhookEvent.SUCCESS_CODE.equals(node.get("code").asText());
                Long amount = node.has("amount") ? node.get("amount").asLong() : null;
                long orderCode = node.get("orderCode").asLong();
                if (paid && amount != null) {
                    payments.put(orderCode, new PayOsPaymentStatus(BillingOrderStatus.PAID.name(), amount, true));
                }
                return new PayOsWebhookEvent(orderCode, paid, amount);
            }
        } catch (Exception ignored) {
            // fall through
        }
        throw new BusinessException("Webhook mock không hợp lệ");
    }
}
