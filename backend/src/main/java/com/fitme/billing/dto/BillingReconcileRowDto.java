package com.fitme.billing.dto;

import lombok.Builder;

import java.time.Instant;
import java.util.UUID;

@Builder
public record BillingReconcileRowDto(
        String orderType,
        UUID orderId,
        long payosOrderCode,
        String dbStatus,
        String payosStatus,
        BillingReconcileMatchKind matchKind,
        long amountVnd,
        Long payosAmountVnd,
        UUID partyId,
        String partyName,
        String partyEmail,
        Instant createdAt,
        Instant paidAt
) {
}
