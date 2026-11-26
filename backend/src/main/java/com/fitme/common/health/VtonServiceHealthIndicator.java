package com.fitme.common.health;

import com.fitme.common.config.FitMeProperties;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.actuate.health.Health;
import org.springframework.boot.actuate.health.HealthIndicator;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

/**
 * Probes the internal ai-vton {@code /health} so UptimeRobot on {@code /actuator/health}
 * also reflects try-on availability without exposing port 8001 publicly.
 */
@Component("vton")
@RequiredArgsConstructor
@Slf4j
public class VtonServiceHealthIndicator implements HealthIndicator {

    private static final int CONNECT_MS = 2_000;
    private static final int READ_MS = 3_000;

    private final FitMeProperties properties;

    @Override
    public Health health() {
        String base = properties.getAi().getVtonBaseUrl();
        if (base == null || base.isBlank()) {
            return Health.unknown().withDetail("reason", "AI_VTON_URL not set").build();
        }
        String url = base.replaceAll("/+$", "") + "/health";
        try {
            SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
            factory.setConnectTimeout(CONNECT_MS);
            factory.setReadTimeout(READ_MS);
            RestClient client = RestClient.builder().requestFactory(factory).build();
            var spec = client.get().uri(url);
            String token = properties.getAi().getVtonInternalToken();
            if (token != null && !token.isBlank()) {
                spec = spec.header("X-Internal-Token", token);
            }
            String body = spec.retrieve().body(String.class);
            return Health.up()
                    .withDetail("url", url)
                    .withDetail("body", body == null ? "" : body.substring(0, Math.min(120, body.length())))
                    .build();
        } catch (Exception ex) {
            log.debug("VTON health probe failed: {}", ex.toString());
            return Health.down(ex).withDetail("url", url).build();
        }
    }
}
