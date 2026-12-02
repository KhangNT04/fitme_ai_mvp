package com.fitme.billing.dto;

import lombok.Builder;

import java.time.Instant;
import java.util.UUID;

@Builder
public record CommerceOrderRowDto(
        String audience,
        UUID orderId,
        long payosOrderCode,
        String status,
        long amountVnd,
        Long listPriceVnd,
        Integer discountPercent,
        String voucherCode,
        UUID partyId,
        String partyName,
        String partyEmail,
        String planName,
        boolean mock,
        Instant createdAt,
        Instant paidAt
) {
}
