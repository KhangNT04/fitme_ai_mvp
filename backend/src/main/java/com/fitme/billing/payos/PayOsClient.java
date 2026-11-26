package com.fitme.billing.payos;

import java.util.Optional;

public interface PayOsClient {

    PayOsPaymentLink createPaymentLink(long orderCode, long amountVnd, String description,
                                       String returnUrl, String cancelUrl);

    PayOsWebhookEvent verifyAndParseWebhook(String rawWebhookBody);

  /** Live PayOS lookup by order code; mock returns overrides when present, otherwise empty for synthetic reconcile. */
    Optional<PayOsPaymentStatus> getPaymentByOrderCode(long orderCode);
}
