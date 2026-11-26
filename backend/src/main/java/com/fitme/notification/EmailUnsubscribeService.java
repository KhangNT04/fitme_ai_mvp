package com.fitme.notification;

import com.fitme.auth.entity.UserAccount;
import com.fitme.auth.repository.UserAccountRepository;
import com.fitme.common.security.JwtService;
import com.fitme.common.time.AppClock;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Service
@RequiredArgsConstructor
public class EmailUnsubscribeService {

    private final JwtService jwtService;
    private final UserAccountRepository userAccountRepository;
    private final AppClock clock;

    /**
     * Idempotent: invalid tokens are ignored (still returns ok); already opted-out accounts are unchanged.
     */
    @Transactional
    public boolean unsubscribe(String token) {
        if (token == null || token.isBlank()) {
            return false;
        }
        return jwtService.resolveMarketingUnsubscribeUser(token.trim())
                .flatMap(userAccountRepository::findById)
                .map(this::markOptOut)
                .orElse(false);
    }

    private boolean markOptOut(UserAccount user) {
        if (user.getMarketingOptOutAt() == null) {
            user.setMarketingOptOutAt(clock.now());
            userAccountRepository.save(user);
        }
        return true;
    }
}