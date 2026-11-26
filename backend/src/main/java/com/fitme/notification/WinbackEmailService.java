package com.fitme.notification;

import com.fitme.auth.entity.UserAccount;
import com.fitme.auth.service.AuthEmailService;
import com.fitme.common.config.FitMeProperties;
import com.fitme.common.security.JwtService;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

/** FitMe-branded winback email with a signed unsubscribe link. */
@Service
@RequiredArgsConstructor
public class WinbackEmailService {

    private final AuthEmailService mail;
    private final JwtService jwtService;
    private final FitMeProperties properties;

    public boolean sendWinback(UserAccount user) {
        String token = jwtService.generateMarketingUnsubscribeToken(user.getId(), user.getEmail());
        String unsubscribeUrl = unsubscribeUrl(token);
        String homeUrl = mail.frontendLink("/discover");
        String ctaUrl = homeUrl != null ? homeUrl : mail.frontendLink("/");
        String name = greetingName(user);
        String subject = "Nhớ bạn · Quay lại thử mặc với FitMe AI";
        String text = "FitMe AI — Nhớ bạn\n\n"
                + "Xin chào " + name + ",\n\n"
                + "Đã một thời gian bạn chưa quay lại FitMe AI. Hãy thử outfit mới, gợi ý size "
                + "và thử mặc bằng AI trên ảnh của chính bạn.\n\n"
                + (ctaUrl != null ? "Khám phá ngay: " + ctaUrl + "\n\n" : "")
                + "Không muốn nhận email nhắc nhở? Hủy đăng ký: " + unsubscribeUrl + "\n\n"
                + "Trân trọng,\nĐội ngũ FitMe AI\n";
        String body = "<p style=\"margin:0 0 12px;\">Xin chào " + CustomerEmailService.escape(name) + ",</p>"
                + "<p style=\"margin:0 0 12px;\">Đã một thời gian bạn chưa quay lại <strong>FitMe AI</strong>. "
                + "Hãy thử outfit mới, gợi ý size và thử mặc bằng AI trên ảnh của chính bạn.</p>"
                + "<p style=\"margin:16px 0 0;font-size:12px;color:#6b6578;\">"
                + "<a href=\"" + CustomerEmailService.escape(unsubscribeUrl) + "\" style=\"color:#6b6578;\">"
                + "Hủy nhận email nhắc nhở</a></p>";
        String html = CustomerEmailService.layout("Chúng tôi nhớ bạn", body, ctaUrl, "Khám phá ngay");
        return mail.sendNotification(user.getEmail(), subject, text, html, "winback");
    }

    private String unsubscribeUrl(String token) {
        String base = properties.getAi().getPublicBaseUrl();
        if (base == null || base.isBlank()) {
            base = "http://localhost:8080";
        }
        String trimmed = base.endsWith("/") ? base.substring(0, base.length() - 1) : base;
        return trimmed + "/api/v1/email/unsubscribe?token="
                + URLEncoder.encode(token, StandardCharsets.UTF_8);
    }

    private static String greetingName(UserAccount user) {
        return user.getDisplayName() == null || user.getDisplayName().isBlank() ? "bạn" : user.getDisplayName();
    }

}