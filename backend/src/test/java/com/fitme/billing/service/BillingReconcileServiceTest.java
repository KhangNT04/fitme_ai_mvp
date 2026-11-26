package com.fitme.billing.service;

import com.fitme.billing.dto.BillingReconcileMatchKind;
import com.fitme.billing.payos.PayOsPaymentStatus;
import com.fitme.common.enums.BillingOrderStatus;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class BillingReconcileServiceTest {

    @Test
    void classifyReconcileOutcomes() {
        assertThat(BillingReconcileService.classify(
                BillingOrderStatus.PAID,
                49_000,
                new PayOsPaymentStatus("PAID", 49_000L, true)))
                .isEqualTo(BillingReconcileMatchKind.MATCH);

        assertThat(BillingReconcileService.classify(
                BillingOrderStatus.PENDING,
                49_000,
                new PayOsPaymentStatus("PAID", 49_000L, true)))
                .isEqualTo(BillingReconcileMatchKind.PAYOS_PAID_DB_NOT_ACTIVATED);

        assertThat(BillingReconcileService.classify(
                BillingOrderStatus.PAID,
                49_000,
                new PayOsPaymentStatus("PENDING", 49_000L, false)))
                .isEqualTo(BillingReconcileMatchKind.DB_PAID_PAYOS_UNPAID);

        assertThat(BillingReconcileService.classify(
                BillingOrderStatus.PAID,
                49_000,
                new PayOsPaymentStatus("PAID", 48_000L, true)))
                .isEqualTo(BillingReconcileMatchKind.AMOUNT_MISMATCH);

        assertThat(BillingReconcileService.classify(BillingOrderStatus.PAID, 49_000, null))
                .isEqualTo(BillingReconcileMatchKind.PAYOS_UNAVAILABLE);
    }
}