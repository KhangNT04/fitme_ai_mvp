package com.fitme.common.ratelimit;

import com.fitme.AbstractIntegrationTest;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class IpRateLimitIntegrationTest extends AbstractIntegrationTest {

    private static final String CLIENT_IP = "198.51.100.77";

    @DynamicPropertySource
    static void tightLoginLimit(DynamicPropertyRegistry registry) {
        registry.add("fitme.rate-limit.login-mfa-max", () -> "3");
        registry.add("fitme.rate-limit.login-mfa-window-seconds", () -> "900");
    }

    @Test
    void login_exceedsPerIpLimit_returns429() throws Exception {
        String body = """
                {"email":"no-such-user@test.fitme.ai","password":"WrongPass1!"}
                """;
        for (int i = 0; i < 3; i++) {
            mockMvc.perform(post("/api/v1/auth/login")
                            .with(request -> {
                                request.setRemoteAddr(CLIENT_IP);
                                return request;
                            })
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isUnauthorized());
        }

        mockMvc.perform(post("/api/v1/auth/login")
                        .with(request -> {
                            request.setRemoteAddr(CLIENT_IP);
                            return request;
                        })
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isTooManyRequests())
                .andExpect(jsonPath("$.errorCode").value("LOGIN_IP_RATE_LIMITED"));
    }
}