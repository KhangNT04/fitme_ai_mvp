package com.fitme.billing.dto;

import lombok.Builder;

import java.time.Instant;
import java.util.UUID;

@Builder
public record CommerceSubscriptionRowDto(
        String audience,
        UUID partyId,
        String partyName,
        String partyEmail,
        String status,
        boolean active,
        Instant startsAt,
        Instant endsAt,
        String planName
) {
}
