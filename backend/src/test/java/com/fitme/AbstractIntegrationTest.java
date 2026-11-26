package com.fitme;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fitme.common.ratelimit.IpRateLimiter;
import com.fitme.common.security.AnonymousSessionFilter;
import com.fitme.support.TestDatabaseManager;
import org.junit.jupiter.api.BeforeEach;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Testcontainers;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Testcontainers
public abstract class AbstractIntegrationTest {

    /** Shared PostgreSQL container; started manually because Docker Desktop API 1.54 may require CLI fallback. */
    private static final PostgreSQLContainer<?> postgres;
    private static final boolean usingFallbackDatabase;

    static {
        PostgreSQLContainer<?> container = new PostgreSQLContainer<>("postgres:16-alpine")
                .withDatabaseName("fitme_test")
                .withUsername("fitme")
                .withPassword("fitme123");
        boolean fallback = false;
        try {
            container.start();
        } catch (Throwable ex) {
            fallback = true;
            TestDatabaseManager.ensureFallbackDatabase();
        }
        postgres = container;
        usingFallbackDatabase = fallback;
    }

    @DynamicPropertySource
    static void configureProperties(DynamicPropertyRegistry registry) {
        if (usingFallbackDatabase) {
            registry.add("spring.datasource.url", TestDatabaseManager::getJdbcUrl);
            registry.add("spring.datasource.username", TestDatabaseManager::getUsername);
            registry.add("spring.datasource.password", TestDatabaseManager::getPassword);
        } else {
            registry.add("spring.datasource.url", postgres::getJdbcUrl);
            registry.add("spring.datasource.username", postgres::getUsername);
            registry.add("spring.datasource.password", postgres::getPassword);
        }
    }

    @Autowired
    protected MockMvc mockMvc;

    @Autowired
    protected ObjectMapper objectMapper;

    @Autowired
    protected org.springframework.jdbc.core.JdbcTemplate jdbc;

    @Autowired
    private IpRateLimiter ipRateLimiter;

    protected static final String SESSION_HEADER = AnonymousSessionFilter.HEADER;

    @BeforeEach
    void resetIpRateLimiterBetweenTests() {
        ipRateLimiter.resetForTests();
    }

    protected String createAnonymousSessionToken() throws Exception {
        MvcResult result = mockMvc.perform(post("/api/v1/sessions/anonymous")
                        .contentType(MediaType.APPLICATION_JSON))
                .andExpect(status().isOk())
                .andReturn();
        JsonNode data = objectMapper.readTree(result.getResponse().getContentAsString()).get("data");
        return data.get("sessionToken").asText();
    }

    /**
     * Registers via captcha + email verification and returns the verify-email payload
     * (includes {@code accessToken} and {@code userId}).
     */
    protected JsonNode registerVerifiedUser(String email, String password, String displayName) throws Exception {
        String code = registerPendingUser(email, password, displayName);

        MvcResult verifyResult = mockMvc.perform(post("/api/v1/auth/verify-email")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"email":"%s","token":"%s"}
                                """.formatted(email, code)))
                .andExpect(status().isOk())
                .andReturn();
        return objectMapper.readTree(verifyResult.getResponse().getContentAsString()).get("data");
    }

    /** Registers via captcha without verifying; returns the (test-exposed) verification code. */
    protected String registerPendingUser(String email, String password, String displayName) throws Exception {
        MvcResult captchaResult = mockMvc.perform(get("/api/v1/auth/captcha"))
                .andExpect(status().isOk())
                .andReturn();
        JsonNode captcha = objectMapper.readTree(captchaResult.getResponse().getContentAsString()).get("data");
        String captchaId = captcha.get("captchaId").asText();
        int answer = parseCaptchaAnswer(captcha.get("question").asText());

        MvcResult registerResult = mockMvc.perform(post("/api/v1/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "email": "%s",
                                  "password": "%s",
                                  "displayName": "%s",
                                  "website": "",
                                  "captchaId": "%s",
                                  "captchaAnswer": "%d",
                                  "formStartedAtMs": %d
                                }
                                """.formatted(
                                email,
                                password,
                                displayName,
                                captchaId,
                                answer,
                                System.currentTimeMillis() - 5_000)))
                .andExpect(status().isOk())
                .andReturn();
        return objectMapper.readTree(registerResult.getResponse().getContentAsString())
                .get("data").get("verificationCode").asText();
    }

    /** Registers a fresh verified consumer and returns its access token (wallet gets the trial Fitken lazily). */
    protected String registerUserAccessToken() throws Exception {
        String email = "consumer-" + java.util.UUID.randomUUID() + "@test.fitme.ai";
        return registerVerifiedUser(email, "Test12345!", "Test Consumer").get("accessToken").asText();
    }

    protected static int parseCaptchaAnswer(String question) {
        String[] parts = question.replace("= ?", "").trim().split("\\+");
        return Integer.parseInt(parts[0].trim()) + Integer.parseInt(parts[1].trim());
    }
}
