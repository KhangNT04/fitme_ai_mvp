package com.fitme.billing.payos;

import com.fitme.common.config.FitMeProperties;
import com.fitme.common.exception.BusinessException;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import vn.payos.PayOS;
import vn.payos.model.v2.paymentRequests.CreatePaymentLinkRequest;
import vn.payos.model.v2.paymentRequests.CreatePaymentLinkResponse;
import vn.payos.model.v2.paymentRequests.PaymentLink;
import vn.payos.model.v2.paymentRequests.PaymentLinkItem;
import vn.payos.model.v2.paymentRequests.PaymentLinkStatus;
import vn.payos.model.webhooks.WebhookData;

import java.util.Optional;

@Component
@ConditionalOnProperty(name = "fitme.payos.mock", havingValue = "false")
@RequiredArgsConstructor
@Slf4j
public class LivePayOsClient implements PayOsClient {

    private final FitMeProperties fitMeProperties;
    private volatile PayOS payOs;

    @Override
    public PayOsPaymentLink createPaymentLink(long orderCode, long amountVnd, String description,
                                              String returnUrl, String cancelUrl) {
        try {
            CreatePaymentLinkRequest request = CreatePaymentLinkRequest.builder()
                    .orderCode(orderCode)
                    .amount(amountVnd)
                    .description(trimDescription(description))
                    .returnUrl(returnUrl)
                    .cancelUrl(cancelUrl)
                    .item(PaymentLinkItem.builder()
                            .name(trimDescription(description))
                            .quantity(1)
                            .price(amountVnd)
                            .build())
                    .build();
            CreatePaymentLinkResponse response = client().paymentRequests().create(request);
            return PayOsPaymentLink.builder()
                    .paymentLinkId(response.getPaymentLinkId())
                    .checkoutUrl(response.getCheckoutUrl())
                    .build();
        } catch (Exception e) {
            throw new BusinessException("Không thể tạo link thanh toán PayOS: " + e.getMessage());
        }
    }

    @Override
    public Optional<PayOsPaymentStatus> getPaymentByOrderCode(long orderCode) {
        try {
            PaymentLink link = client().paymentRequests().get(orderCode);
            PaymentLinkStatus status = link.getStatus();
            boolean paid = status == PaymentLinkStatus.PAID;
            return Optional.of(new PayOsPaymentStatus(
                    status == null ? null : status.name(),
                    link.getAmount(),
                    paid));
        } catch (Exception e) {
            log.debug("PayOS get payment {} failed: {}", orderCode, e.getMessage());
            return Optional.empty();
        }
    }

    @Override
    public PayOsWebhookEvent verifyAndParseWebhook(String rawWebhookBody) {
        try {
            WebhookData data = client().webhooks().verify(rawWebhookBody);
            return new PayOsWebhookEvent(data.getOrderCode(),
                    PayOsWebhookEvent.SUCCESS_CODE.equals(data.getCode()), data.getAmount());
        } catch (Exception e) {
            throw new BusinessException("Webhook PayOS không hợp lệ");
        }
    }

    private PayOS client() {
        if (payOs == null) {
            synchronized (this) {
                if (payOs == null) {
                    var cfg = fitMeProperties.getPayos();
                    payOs = new PayOS(cfg.getClientId(), cfg.getApiKey(), cfg.getChecksumKey());
                }
            }
        }
        return payOs;
    }

    private static String trimDescription(String description) {
        if (description == null || description.isBlank()) {
            return "FitMe";
        }
        return description.length() > 25 ? description.substring(0, 25) : description;
    }
}
