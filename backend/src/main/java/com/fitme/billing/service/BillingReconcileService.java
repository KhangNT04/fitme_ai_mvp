package com.fitme.billing.service;

import com.fitme.billing.dto.BillingReconcileMatchKind;
import com.fitme.billing.dto.BillingReconcileRowDto;
import com.fitme.billing.payos.PayOsClient;
import com.fitme.billing.payos.PayOsPaymentStatus;
import com.fitme.common.config.FitMeProperties;
import com.fitme.common.enums.BillingOrderStatus;
import com.fitme.common.time.AppClock;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.sql.Timestamp;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class BillingReconcileService {

    private static final int MAX_DAYS = 90;

    private final JdbcTemplate jdbc;
    private final PayOsClient payOsClient;
    private final FitMeProperties properties;
    private final AppClock clock;

    public List<BillingReconcileRowDto> reconcile(int days) {
        int window = Math.min(Math.max(days, 1), MAX_DAYS);
        Instant since = clock.now().minus(Duration.ofDays(window));
        List<BillingReconcileRowDto> rows = new ArrayList<>();
        loadConsumerOrders(since, rows);
        loadBrandOrders(since, rows);
        rows.sort((a, b) -> Long.compare(b.payosOrderCode(), a.payosOrderCode()));
        return rows;
    }

    private void loadConsumerOrders(Instant since, List<BillingReconcileRowDto> rows) {
        jdbc.query("""
                SELECT id, payos_order_code, status, amount_vnd
                FROM consumer_billing_orders
                WHERE created_at >= ? AND status IN ('PENDING', 'PAID')
                ORDER BY created_at DESC
                """, rs -> {
            while (rs.next()) {
                rows.add(row(
                        "CONSUMER",
                        rs.getObject("id", UUID.class),
                        rs.getLong("payos_order_code"),
                        BillingOrderStatus.valueOf(rs.getString("status")),
                        rs.getLong("amount_vnd")));
            }
            return null;
        }, Timestamp.from(since));
    }

    private void loadBrandOrders(Instant since, List<BillingReconcileRowDto> rows) {
        jdbc.query("""
                SELECT id, order_code, status, amount
                FROM brand_billing_orders
                WHERE created_at >= ? AND status IN ('PENDING', 'PAID')
                ORDER BY created_at DESC
                """, rs -> {
            while (rs.next()) {
                rows.add(row(
                        "BRAND",
                        rs.getObject("id", UUID.class),
                        rs.getLong("order_code"),
                        BillingOrderStatus.valueOf(rs.getString("status")),
                        rs.getLong("amount")));
            }
            return null;
        }, Timestamp.from(since));
    }

    private BillingReconcileRowDto row(String orderType, UUID orderId, long payosOrderCode,
                                       BillingOrderStatus dbStatus, long amountVnd) {
        Optional<PayOsPaymentStatus> payos = payOsClient.getPaymentByOrderCode(payosOrderCode);
        if (payos.isEmpty() && properties.getPayos().isMock()) {
            payos = Optional.of(PayOsPaymentStatus.fromDb(dbStatus, amountVnd));
        }
        BillingReconcileMatchKind matchKind = classify(dbStatus, amountVnd, payos.orElse(null));
        String payosStatus = payos.map(PayOsPaymentStatus::status).orElse(null);
        return BillingReconcileRowDto.builder()
                .orderType(orderType)
                .orderId(orderId)
                .payosOrderCode(payosOrderCode)
                .dbStatus(dbStatus.name())
                .payosStatus(payosStatus)
                .matchKind(matchKind)
                .build();
    }

    static BillingReconcileMatchKind classify(BillingOrderStatus dbStatus, long amountVnd, PayOsPaymentStatus payos) {
        if (payos == null) {
            return BillingReconcileMatchKind.PAYOS_UNAVAILABLE;
        }
        boolean dbPaid = dbStatus == BillingOrderStatus.PAID;
        boolean payosPaid = payos.paid();
        if (payosPaid && !dbPaid) {
            return BillingReconcileMatchKind.PAYOS_PAID_DB_NOT_ACTIVATED;
        }
        if (dbPaid && !payosPaid) {
            return BillingReconcileMatchKind.DB_PAID_PAYOS_UNPAID;
        }
        if (payosPaid && dbPaid && payos.amountVnd() != null && payos.amountVnd() != amountVnd) {
            return BillingReconcileMatchKind.AMOUNT_MISMATCH;
        }
        return BillingReconcileMatchKind.MATCH;
    }
}