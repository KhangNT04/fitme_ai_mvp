package com.fitme.common.ratelimit;

import com.fitme.common.config.FitMeProperties;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import static org.assertj.core.api.Assertions.assertThat;

class ClientIpResolverTest {

    private final FitMeProperties properties = new FitMeProperties();
    private ClientIpResolver resolver;

    @BeforeEach
    void setUp() {
        resolver = new ClientIpResolver(properties);
    }

    @Test
    void resolve_usesRemoteAddrWhenForwardedNotTrusted() {
        MockHttpServletRequest request = new MockHttpServletRequest();
        request.setRemoteAddr("203.0.113.10");
        request.addHeader("X-Forwarded-For", "198.51.100.1, 10.0.0.1");
        RequestContextHolder.setRequestAttributes(new ServletRequestAttributes(request));

        assertThat(resolver.resolve()).isEqualTo("203.0.113.10");

        RequestContextHolder.resetRequestAttributes();
    }

    @Test
    void resolve_usesFirstForwardedHopWhenTrusted() {
        properties.getRateLimit().setTrustForwardedFor(true);
        MockHttpServletRequest request = new MockHttpServletRequest();
        request.setRemoteAddr("127.0.0.1");
        request.addHeader("X-Forwarded-For", "198.51.100.42, 10.0.0.1");
        RequestContextHolder.setRequestAttributes(new ServletRequestAttributes(request));

        assertThat(resolver.resolve()).isEqualTo("198.51.100.42");

        RequestContextHolder.resetRequestAttributes();
    }
}