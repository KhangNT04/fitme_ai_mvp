package com.fitme.billing.dto;

public enum BillingReconcileMatchKind {
    MATCH,
    DB_PAID_PAYOS_UNPAID,
    PAYOS_PAID_DB_NOT_ACTIVATED,
    AMOUNT_MISMATCH,
    PAYOS_UNAVAILABLE
}