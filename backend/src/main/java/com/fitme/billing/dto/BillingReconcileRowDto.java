package com.fitme.billing.dto;

import lombok.Builder;

import java.util.UUID;

@Builder
public record BillingReconcileRowDto(
        String orderType,
        UUID orderId,
        long payosOrderCode,
        String dbStatus,
        String payosStatus,
        BillingReconcileMatchKind matchKind
) {
}