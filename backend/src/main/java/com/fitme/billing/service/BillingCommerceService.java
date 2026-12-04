package com.fitme.billing.service;

import com.fitme.billing.dto.CommerceOrderRowDto;
import com.fitme.billing.dto.CommerceOverviewDto;
import com.fitme.billing.dto.CommerceSubscriptionRowDto;
import com.fitme.billing.payos.PayOsClient;
import com.fitme.billing.payos.PayOsPaymentStatus;
import com.fitme.brandplus.service.BrandPlusService;
import com.fitme.common.config.FitMeProperties;
import com.fitme.common.enums.BillingOrderStatus;
import com.fitme.common.exception.BusinessException;
import com.fitme.common.exception.NotFoundException;
import com.fitme.common.time.AppClock;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.nio.charset.StandardCharsets;
import java.sql.Timestamp;
import java.time.Duration;
import java.time.Instant;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.UUID;

/**
 * Admin commercial control center: Premium + Brand Plus revenue, ledger, subscriptions, and manual activate.
 */
@Service
@RequiredArgsConstructor
public class BillingCommerceService {

    private static final int MAX_DAYS = 90;
    private static final int MAX_ORDERS = 500;
    private static final int MAX_SUBSCRIPTIONS = 500;

    /** Exclude mock/seed PayOS link ids from “doanh thu thật”. */
    private static final String LIVE_PAYMENT_SQL =
            " AND COALESCE(payos_payment_link_id LIKE 'mock-%'"
                    + " OR payos_payment_link_id LIKE 'seed:%', FALSE) = FALSE";

    private final JdbcTemplate jdbc;
    private final FitMeProperties properties;
    private final AppClock clock;
    private final PayOsClient payOsClient;
    private final ConsumerSubscriptionService consumerSubscriptionService;
    private final BrandPlusService brandPlusService;

    public CommerceOverviewDto overview(int days) {
        int window = clampDays(days);
        Instant since = clock.now().minus(Duration.ofDays(window));
        Timestamp from = Timestamp.from(since);
        Instant now = clock.now();

        CommerceOverviewDto.AudienceSlice consumer = audienceSlice(
                sum("SELECT COALESCE(SUM(amount_vnd),0) FROM consumer_billing_orders WHERE status = 'PAID'"
                        + " AND paid_at >= ?" + LIVE_PAYMENT_SQL, from),
                sum("SELECT COALESCE(SUM(amount_vnd),0) FROM consumer_billing_orders WHERE status = 'PAID' AND paid_at >= ?", from),
                count("SELECT COUNT(*) FROM consumer_billing_orders WHERE status = 'PAID'"
                        + " AND paid_at >= ?" + LIVE_PAYMENT_SQL, from),
                count("SELECT COUNT(DISTINCT user_id) FROM consumer_billing_orders WHERE status = 'PAID'"
                        + " AND paid_at >= ?" + LIVE_PAYMENT_SQL, from),
                count("""
                        SELECT COUNT(*) FROM consumer_subscriptions
                        WHERE status = 'ACTIVE' AND expires_at > ?
                        """, Timestamp.from(now)),
                count("SELECT COUNT(*) FROM consumer_billing_orders WHERE status = 'PENDING' AND created_at >= ?", from),
                count("SELECT COUNT(*) FROM consumer_billing_orders"
                        + " WHERE status IN ('FAILED','CANCELLED','EXPIRED') AND created_at >= ?", from));

        CommerceOverviewDto.AudienceSlice brand = audienceSlice(
                sum("SELECT COALESCE(SUM(amount),0) FROM brand_billing_orders WHERE status = 'PAID'"
                        + " AND paid_at >= ?" + LIVE_PAYMENT_SQL, from),
                sum("SELECT COALESCE(SUM(amount),0) FROM brand_billing_orders WHERE status = 'PAID' AND paid_at >= ?", from),
                count("SELECT COUNT(*) FROM brand_billing_orders WHERE status = 'PAID'"
                        + " AND paid_at >= ?" + LIVE_PAYMENT_SQL, from),
                count("SELECT COUNT(DISTINCT brand_id) FROM brand_billing_orders WHERE status = 'PAID'"
                        + " AND paid_at >= ?" + LIVE_PAYMENT_SQL, from),
                count("""
                        SELECT COUNT(*) FROM brand_subscriptions
                        WHERE status = 'ACTIVE' AND ends_at > ?
                        """, Timestamp.from(now)),
                count("SELECT COUNT(*) FROM brand_billing_orders WHERE status = 'PENDING' AND created_at >= ?", from),
                count("SELECT COUNT(*) FROM brand_billing_orders"
                        + " WHERE status IN ('FAILED','CANCELLED','EXPIRED') AND created_at >= ?", from));

        return CommerceOverviewDto.builder()
                .rangeDays(window)
                .payosMock(properties.getPayos().isMock())
                .consumer(consumer)
                .brand(brand)
                .totalLiveRevenueVnd(consumer.liveRevenueVnd() + brand.liveRevenueVnd())
                .totalRecordedRevenueVnd(consumer.recordedRevenueVnd() + brand.recordedRevenueVnd())
                .totalPaidTransactions(consumer.paidTransactions() + brand.paidTransactions())
                .pendingOrders(consumer.pendingOrders() + brand.pendingOrders())
                .closedUnpaidOrders(consumer.closedUnpaidOrders() + brand.closedUnpaidOrders())
                .build();
    }

    public List<CommerceOrderRowDto> orders(int days, String audience, String status, String q) {
        int window = clampDays(days);
        Instant since = clock.now().minus(Duration.ofDays(window));
        String audienceFilter = normalizeAudience(audience);
        String statusFilter = normalizeStatus(status);
        String query = q == null ? "" : q.trim().toLowerCase(Locale.ROOT);

        List<CommerceOrderRowDto> rows = new ArrayList<>();
        if (audienceFilter == null || "CONSUMER".equals(audienceFilter)) {
            loadConsumerOrders(since, statusFilter, rows);
        }
        if (audienceFilter == null || "BRAND".equals(audienceFilter)) {
            loadBrandOrders(since, statusFilter, rows);
        }
        rows.sort((a, b) -> {
            Instant ac = a.createdAt() == null ? Instant.EPOCH : a.createdAt();
            Instant bc = b.createdAt() == null ? Instant.EPOCH : b.createdAt();
            return bc.compareTo(ac);
        });
        if (!query.isEmpty()) {
            rows = rows.stream().filter(row -> matchesQuery(row, query)).toList();
        }
        if (rows.size() > MAX_ORDERS) {
            return List.copyOf(rows.subList(0, MAX_ORDERS));
        }
        return rows;
    }

    public byte[] ordersCsv(int days, String audience, String status, String q) {
        DateTimeFormatter format = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");
        StringBuilder csv = new StringBuilder("\uFEFF");
        csv.append("Thời gian tạo (GMT+7),Thanh toán (GMT+7),Đối tượng,Trạng thái,Mã PayOS,Số tiền (VND),")
                .append("Giá niêm yết,Giảm %,Voucher,Gói,Khách/Brand,Email,Giả lập\n");
        for (CommerceOrderRowDto row : orders(days, audience, status, q)) {
            csv.append(row.createdAt() == null ? "" : format.format(row.createdAt().atZone(AppClock.BUSINESS_ZONE)))
                    .append(',').append(row.paidAt() == null ? "" : format.format(row.paidAt().atZone(AppClock.BUSINESS_ZONE)))
                    .append(',').append(audienceLabel(row.audience()))
                    .append(',').append(row.status())
                    .append(',').append(row.payosOrderCode())
                    .append(',').append(row.amountVnd())
                    .append(',').append(row.listPriceVnd() == null ? "" : row.listPriceVnd())
                    .append(',').append(row.discountPercent() == null ? "" : row.discountPercent())
                    .append(',').append(csvCell(row.voucherCode()))
                    .append(',').append(csvCell(row.planName()))
                    .append(',').append(csvCell(row.partyName()))
                    .append(',').append(csvCell(row.partyEmail()))
                    .append(',').append(row.mock() ? "Có" : "Không")
                    .append('\n');
        }
        return csv.toString().getBytes(StandardCharsets.UTF_8);
    }

    public List<CommerceSubscriptionRowDto> subscriptions(String audience) {
        String audienceFilter = normalizeAudience(audience);
        Instant now = clock.now();
        List<CommerceSubscriptionRowDto> rows = new ArrayList<>();
        if (audienceFilter == null || "CONSUMER".equals(audienceFilter)) {
            jdbc.query("""
                    SELECT s.user_id, u.display_name, u.email, s.status, s.starts_at, s.expires_at, p.name AS plan_name
                    FROM consumer_subscriptions s
                    JOIN user_accounts u ON u.id = s.user_id
                    LEFT JOIN billing_plans p ON p.id = s.plan_id
                    ORDER BY s.expires_at DESC NULLS LAST
                    """, rs -> {
                while (rs.next()) {
                    Instant ends = toInstant(rs.getTimestamp("expires_at"));
                    String status = rs.getString("status");
                    boolean active = "ACTIVE".equals(status) && ends != null && ends.isAfter(now);
                    rows.add(CommerceSubscriptionRowDto.builder()
                            .audience("CONSUMER")
                            .partyId(rs.getObject("user_id", UUID.class))
                            .partyName(rs.getString("display_name"))
                            .partyEmail(rs.getString("email"))
                            .status(active ? "ACTIVE" : ("ACTIVE".equals(status) ? "EXPIRED" : status))
                            .active(active)
                            .startsAt(toInstant(rs.getTimestamp("starts_at")))
                            .endsAt(ends)
                            .planName(rs.getString("plan_name"))
                            .build());
                }
                return null;
            });
        }
        if (audienceFilter == null || "BRAND".equals(audienceFilter)) {
            jdbc.query("""
                    SELECT s.brand_id, b.name AS brand_name, s.status, s.starts_at, s.ends_at, p.name AS plan_name
                    FROM brand_subscriptions s
                    JOIN brands b ON b.id = s.brand_id
                    LEFT JOIN billing_plans p ON p.id = s.plan_id
                    ORDER BY s.ends_at DESC NULLS LAST
                    """, rs -> {
                while (rs.next()) {
                    Instant ends = toInstant(rs.getTimestamp("ends_at"));
                    String status = rs.getString("status");
                    boolean active = "ACTIVE".equals(status) && ends != null && ends.isAfter(now);
                    rows.add(CommerceSubscriptionRowDto.builder()
                            .audience("BRAND")
                            .partyId(rs.getObject("brand_id", UUID.class))
                            .partyName(rs.getString("brand_name"))
                            .partyEmail(null)
                            .status(active ? "ACTIVE" : ("ACTIVE".equals(status) ? "EXPIRED" : status))
                            .active(active)
                            .startsAt(toInstant(rs.getTimestamp("starts_at")))
                            .endsAt(ends)
                            .planName(rs.getString("plan_name"))
                            .build());
                }
                return null;
            });
        }
        rows.sort((a, b) -> {
            Instant ae = a.endsAt() == null ? Instant.EPOCH : a.endsAt();
            Instant be = b.endsAt() == null ? Instant.EPOCH : b.endsAt();
            return be.compareTo(ae);
        });
        if (rows.size() > MAX_SUBSCRIPTIONS) {
            return List.copyOf(rows.subList(0, MAX_SUBSCRIPTIONS));
        }
        return rows;
    }

    /**
     * Manual ops fix when PayOS already shows PAID but FitMe still PENDING (missed webhook).
     * PayOS is verified outside any transaction; {@code handlePaid} opens its own short TX.
     */
    public CommerceOrderRowDto activate(String audience, UUID orderId) {
        String type = normalizeAudience(audience);
        if (type == null) {
            throw new BusinessException("Đối tượng không hợp lệ (CONSUMER|BRAND)");
        }

        OrderLookup lookup = lookupPendingOrPaid(type, orderId);
        if ("PAID".equals(lookup.status())) {
            return findOrder(type, orderId);
        }

        Optional<PayOsPaymentStatus> payos = payOsClient.getPaymentByOrderCode(lookup.orderCode());
        if (payos.isEmpty() && properties.getPayos().isMock()) {
            payos = Optional.of(new PayOsPaymentStatus(BillingOrderStatus.PAID.name(), lookup.amountVnd(), true));
        }
        if (payos.isEmpty() || !payos.get().paid()) {
            throw new BusinessException("PayOS chưa xác nhận PAID cho đơn này — không thể kích hoạt tay");
        }
        Long payosAmount = payos.get().amountVnd();
        if (payosAmount != null && payosAmount < lookup.amountVnd()) {
            throw new BusinessException("Số tiền PayOS thấp hơn đơn trong hệ thống — không kích hoạt");
        }

        boolean claimed = "CONSUMER".equals(type)
                ? consumerSubscriptionService.handlePaid(lookup.orderCode(), payosAmount)
                : brandPlusService.handlePaid(lookup.orderCode(), payosAmount);
        if (!claimed) {
            throw new NotFoundException("Đơn thanh toán không tồn tại");
        }
        return findOrder(type, orderId);
    }

    private OrderLookup lookupPendingOrPaid(String type, UUID orderId) {
        if ("CONSUMER".equals(type)) {
            OrderLookup row = jdbc.query("""
                    SELECT payos_order_code, amount_vnd, status FROM consumer_billing_orders WHERE id = ?
                    """, rs -> rs.next() ? new OrderLookup(
                    rs.getLong("payos_order_code"), rs.getLong("amount_vnd"), rs.getString("status")
            ) : null, orderId);
            if (row == null) {
                throw new NotFoundException("Đơn thanh toán không tồn tại");
            }
            return row;
        }
        OrderLookup row = jdbc.query("""
                SELECT order_code, amount, status FROM brand_billing_orders WHERE id = ?
                """, rs -> rs.next() ? new OrderLookup(
                rs.getLong("order_code"), rs.getLong("amount"), rs.getString("status")
        ) : null, orderId);
        if (row == null) {
            throw new NotFoundException("Đơn thanh toán không tồn tại");
        }
        return row;
    }

    private CommerceOrderRowDto findOrder(String audience, UUID orderId) {
        CommerceOrderRowDto row;
        if ("CONSUMER".equals(audience)) {
            row = jdbc.query("""
                    SELECT o.id, o.payos_order_code, o.status, o.amount_vnd, o.created_at, o.paid_at,
                           o.payos_payment_link_id, u.id AS party_id, u.display_name, u.email, p.name AS plan_name
                    FROM consumer_billing_orders o
                    JOIN user_accounts u ON u.id = o.user_id
                    LEFT JOIN billing_plans p ON p.id = o.plan_id
                    WHERE o.id = ?
                    """, rs -> {
                if (!rs.next()) {
                    return null;
                }
                String linkId = rs.getString("payos_payment_link_id");
                return CommerceOrderRowDto.builder()
                        .audience("CONSUMER")
                        .orderId(rs.getObject("id", UUID.class))
                        .payosOrderCode(rs.getLong("payos_order_code"))
                        .status(rs.getString("status"))
                        .amountVnd(rs.getLong("amount_vnd"))
                        .partyId(rs.getObject("party_id", UUID.class))
                        .partyName(rs.getString("display_name"))
                        .partyEmail(rs.getString("email"))
                        .planName(rs.getString("plan_name"))
                        .mock(isNonLivePaymentLink(linkId))
                        .createdAt(toInstant(rs.getTimestamp("created_at")))
                        .paidAt(toInstant(rs.getTimestamp("paid_at")))
                        .build();
            }, orderId);
        } else {
            row = jdbc.query("""
                    SELECT o.id, o.order_code, o.status, o.amount, o.list_price, o.discount_percent_applied,
                           o.created_at, o.paid_at, o.payos_payment_link_id,
                           b.id AS party_id, b.name AS brand_name, p.name AS plan_name, v.code AS voucher_code
                    FROM brand_billing_orders o
                    JOIN brands b ON b.id = o.brand_id
                    LEFT JOIN billing_plans p ON p.id = o.plan_id
                    LEFT JOIN brand_vouchers v ON v.id = o.voucher_id
                    WHERE o.id = ?
                    """, rs -> {
                if (!rs.next()) {
                    return null;
                }
                String linkId = rs.getString("payos_payment_link_id");
                return CommerceOrderRowDto.builder()
                        .audience("BRAND")
                        .orderId(rs.getObject("id", UUID.class))
                        .payosOrderCode(rs.getLong("order_code"))
                        .status(rs.getString("status"))
                        .amountVnd(rs.getLong("amount"))
                        .listPriceVnd(rs.getLong("list_price"))
                        .discountPercent(rs.getInt("discount_percent_applied"))
                        .voucherCode(rs.getString("voucher_code"))
                        .partyId(rs.getObject("party_id", UUID.class))
                        .partyName(rs.getString("brand_name"))
                        .planName(rs.getString("plan_name"))
                        .mock(isNonLivePaymentLink(linkId))
                        .createdAt(toInstant(rs.getTimestamp("created_at")))
                        .paidAt(toInstant(rs.getTimestamp("paid_at")))
                        .build();
            }, orderId);
        }
        if (row == null) {
            throw new NotFoundException("Đơn thanh toán không tồn tại");
        }
        return row;
    }

    private void loadConsumerOrders(Instant since, String statusFilter, List<CommerceOrderRowDto> rows) {
        StringBuilder sql = new StringBuilder("""
                SELECT o.id, o.payos_order_code, o.status, o.amount_vnd, o.created_at, o.paid_at,
                       o.payos_payment_link_id, u.id AS party_id, u.display_name, u.email, p.name AS plan_name
                FROM consumer_billing_orders o
                JOIN user_accounts u ON u.id = o.user_id
                LEFT JOIN billing_plans p ON p.id = o.plan_id
                WHERE o.created_at >= ?
                """);
        List<Object> args = new ArrayList<>();
        args.add(Timestamp.from(since));
        appendStatusFilter(sql, args, statusFilter);
        sql.append(" ORDER BY o.created_at DESC");

        jdbc.query(sql.toString(), rs -> {
            while (rs.next()) {
                String linkId = rs.getString("payos_payment_link_id");
                rows.add(CommerceOrderRowDto.builder()
                        .audience("CONSUMER")
                        .orderId(rs.getObject("id", UUID.class))
                        .payosOrderCode(rs.getLong("payos_order_code"))
                        .status(rs.getString("status"))
                        .amountVnd(rs.getLong("amount_vnd"))
                        .listPriceVnd(null)
                        .discountPercent(null)
                        .voucherCode(null)
                        .partyId(rs.getObject("party_id", UUID.class))
                        .partyName(rs.getString("display_name"))
                        .partyEmail(rs.getString("email"))
                        .planName(rs.getString("plan_name"))
                        .mock(isNonLivePaymentLink(linkId))
                        .createdAt(toInstant(rs.getTimestamp("created_at")))
                        .paidAt(toInstant(rs.getTimestamp("paid_at")))
                        .build());
            }
            return null;
        }, args.toArray());
    }

    private void loadBrandOrders(Instant since, String statusFilter, List<CommerceOrderRowDto> rows) {
        StringBuilder sql = new StringBuilder("""
                SELECT o.id, o.order_code, o.status, o.amount, o.list_price, o.discount_percent_applied,
                       o.created_at, o.paid_at, o.payos_payment_link_id,
                       b.id AS party_id, b.name AS brand_name, p.name AS plan_name, v.code AS voucher_code
                FROM brand_billing_orders o
                JOIN brands b ON b.id = o.brand_id
                LEFT JOIN billing_plans p ON p.id = o.plan_id
                LEFT JOIN brand_vouchers v ON v.id = o.voucher_id
                WHERE o.created_at >= ?
                """);
        List<Object> args = new ArrayList<>();
        args.add(Timestamp.from(since));
        appendStatusFilter(sql, args, statusFilter);
        sql.append(" ORDER BY o.created_at DESC");

        jdbc.query(sql.toString(), rs -> {
            while (rs.next()) {
                String linkId = rs.getString("payos_payment_link_id");
                rows.add(CommerceOrderRowDto.builder()
                        .audience("BRAND")
                        .orderId(rs.getObject("id", UUID.class))
                        .payosOrderCode(rs.getLong("order_code"))
                        .status(rs.getString("status"))
                        .amountVnd(rs.getLong("amount"))
                        .listPriceVnd(rs.getLong("list_price"))
                        .discountPercent(rs.getInt("discount_percent_applied"))
                        .voucherCode(rs.getString("voucher_code"))
                        .partyId(rs.getObject("party_id", UUID.class))
                        .partyName(rs.getString("brand_name"))
                        .partyEmail(null)
                        .planName(rs.getString("plan_name"))
                        .mock(isNonLivePaymentLink(linkId))
                        .createdAt(toInstant(rs.getTimestamp("created_at")))
                        .paidAt(toInstant(rs.getTimestamp("paid_at")))
                        .build());
            }
            return null;
        }, args.toArray());
    }

    static boolean isNonLivePaymentLink(String linkId) {
        if (linkId == null || linkId.isBlank()) {
            return false;
        }
        String lower = linkId.toLowerCase(Locale.ROOT);
        return lower.startsWith("mock-") || lower.startsWith("seed:");
    }

    private static void appendStatusFilter(StringBuilder sql, List<Object> args, String statusFilter) {
        if (statusFilter == null) {
            return;
        }
        if ("CLOSED_UNPAID".equals(statusFilter)) {
            sql.append(" AND o.status IN ('FAILED','CANCELLED','EXPIRED') ");
            return;
        }
        sql.append(" AND o.status = ? ");
        args.add(statusFilter);
    }

    private static boolean matchesQuery(CommerceOrderRowDto row, String q) {
        return contains(row.partyName(), q)
                || contains(row.partyEmail(), q)
                || contains(row.planName(), q)
                || contains(row.voucherCode(), q)
                || String.valueOf(row.payosOrderCode()).contains(q)
                || contains(row.orderId().toString(), q);
    }

    private static boolean contains(String value, String q) {
        return value != null && value.toLowerCase(Locale.ROOT).contains(q);
    }

    private CommerceOverviewDto.AudienceSlice audienceSlice(
            long liveRevenue,
            long recordedRevenue,
            long paidTx,
            long payingParties,
            long activeSubs,
            long pending,
            long closedUnpaid) {
        return CommerceOverviewDto.AudienceSlice.builder()
                .liveRevenueVnd(liveRevenue)
                .recordedRevenueVnd(recordedRevenue)
                .paidTransactions(paidTx)
                .payingParties(payingParties)
                .activeSubscriptions(activeSubs)
                .pendingOrders(pending)
                .closedUnpaidOrders(closedUnpaid)
                .build();
    }

    private long count(String sql, Object... args) {
        Long value = jdbc.queryForObject(sql, Long.class, args);
        return value == null ? 0L : value;
    }

    private long sum(String sql, Object... args) {
        Long value = jdbc.queryForObject(sql, Long.class, args);
        return value == null ? 0L : value;
    }

    private static int clampDays(int days) {
        return Math.min(Math.max(days, 1), MAX_DAYS);
    }

    private static String normalizeAudience(String audience) {
        if (audience == null || audience.isBlank() || "ALL".equalsIgnoreCase(audience)) {
            return null;
        }
        String upper = audience.trim().toUpperCase(Locale.ROOT);
        if ("CONSUMER".equals(upper) || "BRAND".equals(upper)) {
            return upper;
        }
        throw new BusinessException("Đối tượng không hợp lệ (CONSUMER|BRAND)");
    }

    private static String normalizeStatus(String status) {
        if (status == null || status.isBlank() || "ALL".equalsIgnoreCase(status)) {
            return null;
        }
        String upper = status.trim().toUpperCase(Locale.ROOT);
        if ("CLOSED_UNPAID".equals(upper)) {
            return upper;
        }
        try {
            BillingOrderStatus.valueOf(upper);
            return upper;
        } catch (IllegalArgumentException e) {
            throw new BusinessException("Trạng thái đơn không hợp lệ");
        }
    }

    private static String audienceLabel(String audience) {
        return "BRAND".equals(audience) ? "Brand Plus" : "Premium";
    }

    private static String csvCell(String value) {
        if (value == null) {
            return "";
        }
        String escaped = value.replace("\"", "\"\"");
        return "\"" + escaped + "\"";
    }

    private static Instant toInstant(Timestamp ts) {
        return ts == null ? null : ts.toInstant();
    }

    private record OrderLookup(long orderCode, long amountVnd, String status) {
    }
}
