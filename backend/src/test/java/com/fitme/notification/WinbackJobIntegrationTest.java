package com.fitme.notification;

import com.fitme.AbstractIntegrationTest;
import com.fitme.auth.service.AuthEmailService;
import com.fitme.common.security.JwtService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.TestPropertySource;
import org.springframework.boot.test.mock.mockito.SpyBean;

import java.time.LocalDate;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.timeout;
import static org.mockito.Mockito.verify;

@TestPropertySource(properties = "fitme.winback.enabled=true")
class WinbackJobIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private WinbackJob winbackJob;

    @SpyBean
    private AuthEmailService mail;

    @Autowired
    private JwtService jwtService;

    @Test
    void job_sendsWinbackToInactiveVerifiedUser() throws Exception {
        String access = registerUserAccessToken();
        UUID userId = jwtService.getUserId(access);
        String email = jdbc.queryForObject("SELECT email FROM user_accounts WHERE id = ?", String.class, userId);

        jdbc.update("UPDATE user_accounts SET created_at = NOW() - INTERVAL '14 days' WHERE id = ?", userId);
        jdbc.update("DELETE FROM user_activity_days WHERE user_id = ?", userId);
        jdbc.update(
                "INSERT INTO user_activity_days (user_id, activity_date) VALUES (?, ?) ON CONFLICT DO NOTHING",
                userId,
                LocalDate.now().minusDays(10));

        winbackJob.sendWinbackEmails();

        verify(mail, timeout(5000)).sendNotification(eq(email), contains("Nhớ bạn"), anyString(),
                contains("Hủy nhận"), eq("winback"));
    }
}