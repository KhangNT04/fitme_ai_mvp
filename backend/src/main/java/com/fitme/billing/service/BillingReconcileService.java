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
        rows.sort((a, b) -> {
            Instant ac = a.createdAt() == null ? Instant.EPOCH : a.createdAt();
            Instant bc = b.createdAt() == null ? Instant.EPOCH : b.createdAt();
            int byTime = bc.compareTo(ac);
            return byTime != 0 ? byTime : Long.compare(b.payosOrderCode(), a.payosOrderCode());
        });
        return rows;
    }

    private void loadConsumerOrders(Instant since, List<BillingReconcileRowDto> rows) {
        jdbc.query("""
                SELECT o.id, o.payos_order_code, o.status, o.amount_vnd, o.created_at, o.paid_at,
                       u.id AS party_id, u.display_name AS party_name, u.email AS party_email
                FROM consumer_billing_orders o
                JOIN user_accounts u ON u.id = o.user_id
                WHERE o.created_at >= ? AND o.status IN ('PENDING', 'PAID')
                ORDER BY o.created_at DESC
                """, rs -> {
            while (rs.next()) {
                rows.add(row(
                        "CONSUMER",
                        rs.getObject("id", UUID.class),
                        rs.getLong("payos_order_code"),
                        BillingOrderStatus.valueOf(rs.getString("status")),
                        rs.getLong("amount_vnd"),
                        rs.getObject("party_id", UUID.class),
                        rs.getString("party_name"),
                        rs.getString("party_email"),
                        toInstant(rs.getTimestamp("created_at")),
                        toInstant(rs.getTimestamp("paid_at"))));
            }
            return null;
        }, Timestamp.from(since));
    }

    private void loadBrandOrders(Instant since, List<BillingReconcileRowDto> rows) {
        jdbc.query("""
                SELECT o.id, o.order_code, o.status, o.amount, o.created_at, o.paid_at,
                       b.id AS party_id, b.name AS party_name, NULL::text AS party_email
                FROM brand_billing_orders o
                JOIN brands b ON b.id = o.brand_id
                WHERE o.created_at >= ? AND o.status IN ('PENDING', 'PAID')
                ORDER BY o.created_at DESC
                """, rs -> {
            while (rs.next()) {
                rows.add(row(
                        "BRAND",
                        rs.getObject("id", UUID.class),
                        rs.getLong("order_code"),
                        BillingOrderStatus.valueOf(rs.getString("status")),
                        rs.getLong("amount"),
                        rs.getObject("party_id", UUID.class),
                        rs.getString("party_name"),
                        rs.getString("party_email"),
                        toInstant(rs.getTimestamp("created_at")),
                        toInstant(rs.getTimestamp("paid_at"))));
            }
            return null;
        }, Timestamp.from(since));
    }

    private BillingReconcileRowDto row(String orderType, UUID orderId, long payosOrderCode,
                                       BillingOrderStatus dbStatus, long amountVnd,
                                       UUID partyId, String partyName, String partyEmail,
                                       Instant createdAt, Instant paidAt) {
        Optional<PayOsPaymentStatus> payos = payOsClient.getPaymentByOrderCode(payosOrderCode);
        if (payos.isEmpty() && properties.getPayos().isMock()) {
            payos = Optional.of(PayOsPaymentStatus.fromDb(dbStatus, amountVnd));
        }
        BillingReconcileMatchKind matchKind = classify(dbStatus, amountVnd, payos.orElse(null));
        String payosStatus = payos.map(PayOsPaymentStatus::status).orElse(null);
        Long payosAmount = payos.map(PayOsPaymentStatus::amountVnd).orElse(null);
        return BillingReconcileRowDto.builder()
                .orderType(orderType)
                .orderId(orderId)
                .payosOrderCode(payosOrderCode)
                .dbStatus(dbStatus.name())
                .payosStatus(payosStatus)
                .matchKind(matchKind)
                .amountVnd(amountVnd)
                .payosAmountVnd(payosAmount)
                .partyId(partyId)
                .partyName(partyName)
                .partyEmail(partyEmail)
                .createdAt(createdAt)
                .paidAt(paidAt)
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

    private static Instant toInstant(Timestamp ts) {
        return ts == null ? null : ts.toInstant();
    }
}
