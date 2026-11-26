package com.fitme.notification;

import com.fitme.auth.service.AuthEmailService;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;

import static com.fitme.notification.CustomerEmailService.escape;
import static com.fitme.notification.CustomerEmailService.layout;

@Service
@RequiredArgsConstructor
public class BillingPendingAlertEmailService {

    private final AuthEmailService mail;

    /** @return how many admins the alert was delivered to */
    public int sendStalePendingAlert(List<String> adminEmails, int orderCount, int consumerCount, int brandCount) {
        String heading = orderCount + " đơn PayOS chờ quá 30 phút";
        String message = "Có " + orderCount + " đơn thanh toán vẫn ở trạng thái PENDING (> 30 phút): "
                + consumerCount + " Premium, " + brandCount + " Brand Plus. Kiểm tra webhook PayOS và trang đối soát.";
        String reconcileLink = mail.frontendLink("/admin/billing/reconcile");
        String text = "FitMe AI — " + heading + "\n\n"
                + message + "\n\n"
                + (reconcileLink == null ? "" : "Đối soát: " + reconcileLink + "\n");
        String html = layout(heading,
                "<p style=\"margin:0 0 12px;\">" + escape(message) + "</p>"
                        + (reconcileLink == null ? "" : "<p style=\"margin:0;\"><a href=\""
                        + escape(reconcileLink) + "\">Mở trang đối soát</a></p>"),
                reconcileLink, "Đối soát PayOS");

        int delivered = 0;
        for (String email : adminEmails) {
            if (mail.sendNotification(email, "FitMe · " + heading, text, html, "billing pending alert")) {
                delivered++;
            }
        }
        return delivered;
    }
}