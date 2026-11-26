package com.fitme.common.ratelimit;

import com.fitme.common.config.FitMeProperties;
import com.fitme.common.exception.TooManyRequestsException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.time.Instant;
import java.util.concurrent.ConcurrentHashMap;

/** In-memory per-IP rate limiter (single instance; see INF-14 for multi-instance limits). */
@Component
@RequiredArgsConstructor
public class IpRateLimiter {

    public enum Bucket {
        LOGIN_MFA(
                "Quá nhiều lần đăng nhập từ địa chỉ này. Vui lòng thử lại sau.",
                "LOGIN_IP_RATE_LIMITED"),
        CAPTCHA(
                "Quá nhiều yêu cầu captcha từ địa chỉ này. Vui lòng thử lại sau.",
                "CAPTCHA_IP_RATE_LIMITED"),
        ANONYMOUS_SESSION(
                "Quá nhiều phiên ẩn danh được tạo từ địa chỉ này. Vui lòng thử lại sau.",
                "ANONYMOUS_SESSION_IP_RATE_LIMITED"),
        STYLIST_CHAT_SEND(
                "Quá nhiều tin nhắn từ địa chỉ này. Vui lòng thử lại sau.",
                "CHAT_IP_RATE_LIMITED"),
        TRY_ON_GENERATE(
                "Quá nhiều lần thử mặc từ địa chỉ này. Vui lòng thử lại sau.",
                "TRY_ON_IP_RATE_LIMITED"),
        REGISTER(
                "Quá nhiều lần đăng ký từ địa chỉ này. Vui lòng thử lại sau.",
                "REGISTER_IP_RATE_LIMITED");

        private final String message;
        private final String code;

        Bucket(String message, String code) {
            this.message = message;
            this.code = code;
        }
    }

    private final FitMeProperties properties;
    private final ClientIpResolver clientIpResolver;
    private final ConcurrentHashMap<String, Window> windows = new ConcurrentHashMap<>();

    private record Window(Instant windowStart, int count) {}

    public void check(Bucket bucket) {
        int max = maxFor(bucket);
        long windowSeconds = windowSecondsFor(bucket);
        if (max <= 0 || windowSeconds <= 0) {
            return;
        }
        String ip = clientIpResolver.resolve();
        String key = bucket.name() + ":" + ip;
        Instant now = Instant.now();
        Window updated = windows.compute(key, (k, current) -> {
            if (current == null || now.isAfter(current.windowStart().plusSeconds(windowSeconds))) {
                return new Window(now, 1);
            }
            return new Window(current.windowStart(), current.count() + 1);
        });
        if (updated.count() > max) {
            throw new TooManyRequestsException(bucket.message, bucket.code);
        }
    }

    /** Clears all in-memory counters (tests only — shared Spring context keeps buckets across IT classes). */
    public void resetForTests() {
        windows.clear();
    }

    private int maxFor(Bucket bucket) {
        FitMeProperties.RateLimit cfg = properties.getRateLimit();
        return switch (bucket) {
            case LOGIN_MFA -> cfg.getLoginMfaMax();
            case CAPTCHA -> cfg.getCaptchaMax();
            case ANONYMOUS_SESSION -> cfg.getAnonymousSessionMax();
            case STYLIST_CHAT_SEND -> cfg.getStylistChatSendMax();
            case TRY_ON_GENERATE -> cfg.getTryOnGenerateMax();
            case REGISTER -> cfg.getRegisterMax();
        };
    }

    private long windowSecondsFor(Bucket bucket) {
        FitMeProperties.RateLimit cfg = properties.getRateLimit();
        return switch (bucket) {
            case LOGIN_MFA -> cfg.getLoginMfaWindowSeconds();
            case CAPTCHA -> cfg.getCaptchaWindowSeconds();
            case ANONYMOUS_SESSION -> cfg.getAnonymousSessionWindowSeconds();
            case STYLIST_CHAT_SEND -> cfg.getStylistChatSendWindowSeconds();
            case TRY_ON_GENERATE -> cfg.getTryOnGenerateWindowSeconds();
            case REGISTER -> cfg.getRegisterWindowSeconds();
        };
    }
}