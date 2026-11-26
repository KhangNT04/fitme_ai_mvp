package com.fitme.notification;

import com.fitme.AbstractIntegrationTest;
import com.fitme.auth.entity.UserAccount;
import com.fitme.auth.repository.UserAccountRepository;
import com.fitme.common.security.JwtService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class WinbackUnsubscribeIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private JwtService jwtService;

    @Autowired
    private UserAccountRepository userAccountRepository;

    @Test
    void unsubscribe_isIdempotentAndPublic() throws Exception {
        String access = registerUserAccessToken();
        UUID userId = jwtService.getUserId(access);
        UserAccount user = userAccountRepository.findById(userId).orElseThrow();
        String token = jwtService.generateMarketingUnsubscribeToken(userId, user.getEmail());

        mockMvc.perform(get("/api/v1/email/unsubscribe").param("token", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.unsubscribed").value("true"));

        user = userAccountRepository.findById(userId).orElseThrow();
        assertThat(user.getMarketingOptOutAt()).isNotNull();
        var firstOptOut = user.getMarketingOptOutAt();

        mockMvc.perform(post("/api/v1/email/unsubscribe").param("token", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.unsubscribed").value("true"));

        user = userAccountRepository.findById(userId).orElseThrow();
        assertThat(user.getMarketingOptOutAt()).isEqualTo(firstOptOut);
    }

    @Test
    void unsubscribe_invalidTokenStillOk() throws Exception {
        mockMvc.perform(get("/api/v1/email/unsubscribe").param("token", "not-a-jwt"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.unsubscribed").value("false"));
    }
}