package com.fitme.billing.dto;

import lombok.Builder;

@Builder
public record CommerceOverviewDto(
        int rangeDays,
        boolean payosMock,
        AudienceSlice consumer,
        AudienceSlice brand,
        long totalLiveRevenueVnd,
        long totalRecordedRevenueVnd,
        long totalPaidTransactions,
        long pendingOrders,
        long closedUnpaidOrders,
        long reconcileMismatches
) {
    @Builder
    public record AudienceSlice(
            long liveRevenueVnd,
            long recordedRevenueVnd,
            long paidTransactions,
            long payingParties,
            long activeSubscriptions,
            long pendingOrders,
            long closedUnpaidOrders
    ) {
    }
}
