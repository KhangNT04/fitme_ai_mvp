package com.fitme.common.ratelimit;

import com.fitme.common.config.FitMeProperties;
import com.fitme.common.exception.TooManyRequestsException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class IpRateLimiterTest {

    private final FitMeProperties properties = new FitMeProperties();
    private final ClientIpResolver clientIpResolver = mock(ClientIpResolver.class);
    private IpRateLimiter limiter;

    @BeforeEach
    void setUp() {
        when(clientIpResolver.resolve()).thenReturn("203.0.113.55");
        limiter = new IpRateLimiter(properties, clientIpResolver);
    }

    @Test
    void check_allowsUpToMaxThenRejects() {
        properties.getRateLimit().setLoginMfaMax(2);
        properties.getRateLimit().setLoginMfaWindowSeconds(900);

        assertThatCode(() -> limiter.check(IpRateLimiter.Bucket.LOGIN_MFA)).doesNotThrowAnyException();
        assertThatCode(() -> limiter.check(IpRateLimiter.Bucket.LOGIN_MFA)).doesNotThrowAnyException();
        assertThatThrownBy(() -> limiter.check(IpRateLimiter.Bucket.LOGIN_MFA))
                .isInstanceOf(TooManyRequestsException.class)
                .hasMessageContaining("đăng nhập");
    }

    @Test
    void check_skippedWhenMaxIsZero() {
        properties.getRateLimit().setCaptchaMax(0);
        for (int i = 0; i < 50; i++) {
            assertThatCode(() -> limiter.check(IpRateLimiter.Bucket.CAPTCHA)).doesNotThrowAnyException();
        }
    }

    @Test
    void register_allowsUpToMaxThenRejects() {
        properties.getRateLimit().setRegisterMax(2);
        properties.getRateLimit().setRegisterWindowSeconds(900);

        assertThatCode(() -> limiter.check(IpRateLimiter.Bucket.REGISTER)).doesNotThrowAnyException();
        assertThatCode(() -> limiter.check(IpRateLimiter.Bucket.REGISTER)).doesNotThrowAnyException();
        assertThatThrownBy(() -> limiter.check(IpRateLimiter.Bucket.REGISTER))
                .isInstanceOf(TooManyRequestsException.class)
                .hasMessageContaining("đăng ký");
    }
}