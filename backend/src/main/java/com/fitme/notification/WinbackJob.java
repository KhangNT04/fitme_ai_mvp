package com.fitme.notification;

import com.fitme.auth.entity.UserAccount;
import com.fitme.auth.repository.UserAccountRepository;
import com.fitme.common.config.FitMeProperties;
import com.fitme.common.time.AppClock;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

/**
 * Sends winback emails to consumer accounts inactive for at least 7 days (Asia/Ho_Chi_Minh),
 * at most once per 30 days, unless they opted out of marketing.
 */
@Component
@RequiredArgsConstructor
@Slf4j
public class WinbackJob {

    private static final String CANDIDATE_IDS = """
            SELECT u.id
            FROM user_accounts u
            WHERE u.role = 'USER'
              AND u.status = 'ACTIVE'
              AND u.email_verified = true
              AND u.marketing_opt_out_at IS NULL
              AND (u.last_winback_email_at IS NULL OR u.last_winback_email_at < ?)
              AND COALESCE(
                    (SELECT MAX(a.activity_date) FROM user_activity_days a WHERE a.user_id = u.id),
                    (u.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date
                  ) <= (?::date - INTERVAL '7 days')
            ORDER BY u.created_at
            LIMIT 500
            """;

    private final FitMeProperties properties;
    private final JdbcTemplate jdbc;
    private final UserAccountRepository userAccountRepository;
    private final WinbackEmailService winbackEmailService;
    private final AppClock clock;

    @Scheduled(cron = "0 0 9 * * *", zone = "Asia/Ho_Chi_Minh")
    @Transactional
    public void sendWinbackEmails() {
        if (!properties.getWinback().isEnabled()) {
            return;
        }
        Instant now = clock.now();
        Instant winbackCooldownBefore = now.minusSeconds(30L * 24 * 60 * 60);
        var today = clock.today();

        List<UUID> ids = jdbc.query(CANDIDATE_IDS, (rs, rowNum) -> UUID.fromString(rs.getString("id")),
                Timestamp.from(winbackCooldownBefore),
                java.sql.Date.valueOf(today));

        int sent = 0;
        int failed = 0;
        for (UUID id : ids) {
            UserAccount user = userAccountRepository.findById(id).orElse(null);
            if (user == null) {
                continue;
            }
            if (user.getMarketingOptOutAt() != null) {
                continue;
            }
            if (user.getLastWinbackEmailAt() != null && user.getLastWinbackEmailAt().isAfter(winbackCooldownBefore)) {
                continue;
            }
            boolean delivered = winbackEmailService.sendWinback(user);
            if (delivered) {
                user.setLastWinbackEmailAt(now);
                userAccountRepository.save(user);
                sent++;
            } else {
                failed++;
            }
        }
        if (sent > 0 || failed > 0) {
            log.info("[WINBACK] sent={} failed={} candidates={}", sent, failed, ids.size());
        }
    }
}