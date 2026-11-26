package com.fitme.billing.payos;

import com.fitme.common.enums.BillingOrderStatus;

/** Snapshot of a PayOS payment link for admin reconcile. */
public record PayOsPaymentStatus(String status, Long amountVnd, boolean paid) {

    public static PayOsPaymentStatus fromDb(BillingOrderStatus dbStatus, long amountVnd) {
        return new PayOsPaymentStatus(dbStatus.name(), amountVnd, dbStatus == BillingOrderStatus.PAID);
    }
}