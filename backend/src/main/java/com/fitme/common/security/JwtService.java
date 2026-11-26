package com.fitme.common.security;

import com.fitme.auth.entity.RefreshTokenRevocation;
import com.fitme.auth.repository.RefreshTokenRevocationRepository;
import com.fitme.common.config.FitMeProperties;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.stereotype.Service;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Date;
import java.util.HexFormat;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.function.Function;

@Service
public class JwtService {

    public static final String CLAIM_USER_ID = "userId";
    public static final String CLAIM_TOKEN_TYPE = "type";
    public static final String TYPE_ACCESS = "access";
    public static final String TYPE_REFRESH = "refresh";
    public static final String TYPE_PASSWORD_RESET = "password_reset";
    public static final String TYPE_MFA_CHALLENGE = "mfa_challenge";
    public static final String TYPE_MARKETING_UNSUBSCRIBE = "marketing_unsubscribe";
    private static final long MARKETING_UNSUBSCRIBE_TTL_MS = 365L * 24 * 60 * 60 * 1000;
    /** Present (true) on access/refresh tokens of sessions that signed in with a second factor. */
    public static final String CLAIM_MFA = "mfa";
    private static final String CLAIM_PASSWORD_FINGERPRINT = "pwd";
    private static final long MFA_CHALLENGE_TTL_MS = 5 * 60 * 1000;

    private final FitMeProperties properties;
    private final SecretKey secretKey;
    private final RefreshTokenRevocationRepository revocationRepository;

    public JwtService(FitMeProperties properties, RefreshTokenRevocationRepository revocationRepository) {
        this.properties = properties;
        this.secretKey = Keys.hmacShaKeyFor(properties.getJwt().getSecret().getBytes(StandardCharsets.UTF_8));
        this.revocationRepository = revocationRepository;
    }

    public String generateAccessToken(UUID userId, String email, String role) {
        return generateAccessToken(userId, email, role, false);
    }

    public String generateAccessToken(UUID userId, String email, String role, boolean mfa) {
        return buildToken(userId, email, role, TYPE_ACCESS, properties.getJwt().getAccessExpiration(), mfa);
    }

    public String generateRefreshToken(UUID userId, String email, String role) {
        return generateRefreshToken(userId, email, role, false);
    }

    public String generateRefreshToken(UUID userId, String email, String role, boolean mfa) {
        return buildToken(userId, email, role, TYPE_REFRESH, properties.getJwt().getRefreshExpiration(), mfa);
    }

    private String buildToken(UUID userId, String email, String role, String type, long expirationMs, boolean mfa) {
        Date now = new Date();
        Date expiry = new Date(now.getTime() + expirationMs);
        var builder = Jwts.builder()
                .id(UUID.randomUUID().toString())
                .subject(email)
                .claims(Map.of(
                        CLAIM_USER_ID, userId.toString(),
                        CLAIM_TOKEN_TYPE, type,
                        "role", role
                ));
        if (mfa) {
            builder.claim(CLAIM_MFA, true);
        }
        return builder
                .issuedAt(now)
                .expiration(expiry)
                .signWith(secretKey)
                .compact();
    }

    public boolean isMfaVerified(String token) {
        return Boolean.TRUE.equals(parseClaims(token).get(CLAIM_MFA, Boolean.class));
    }

    public Claims parseClaims(String token) {
        return Jwts.parser()
                .verifyWith(secretKey)
                .build()
                .parseSignedClaims(token)
                .getPayload();
    }

    public boolean isAccessToken(String token) {
        return TYPE_ACCESS.equals(parseClaims(token).get(CLAIM_TOKEN_TYPE, String.class));
    }

    public boolean isRefreshToken(String token) {
        return TYPE_REFRESH.equals(parseClaims(token).get(CLAIM_TOKEN_TYPE, String.class));
    }

    public UUID getUserId(String token) {
        return UUID.fromString(parseClaims(token).get(CLAIM_USER_ID, String.class));
    }

    public String getEmail(String token) {
        return parseClaims(token).getSubject();
    }

    /**
     * True when the token predates the account's last password change. JWT {@code iat} has second precision,
     * so the change instant is truncated to seconds: tokens issued in the same second as the change stay valid.
     */
    public boolean issuedBeforePasswordChange(String token, Instant passwordChangedAt) {
        if (passwordChangedAt == null) {
            return false;
        }
        Date issuedAt = parseClaims(token).getIssuedAt();
        return issuedAt == null || issuedAt.toInstant().isBefore(passwordChangedAt.truncatedTo(ChronoUnit.SECONDS));
    }

    public void revokeRefreshToken(String token) {
        revocationRepository.save(RefreshTokenRevocation.builder()
                .tokenHash(hashToken(token))
                .revokedAt(Instant.now())
                .build());
    }

    public boolean isRefreshTokenRevoked(String token) {
        return revocationRepository.existsById(hashToken(token));
    }

    /**
     * Stateless reset token: survives restarts, and stops working once the password changes because it
     * embeds a fingerprint of the password hash it was issued against.
     */
    public String generatePasswordResetToken(UUID userId, String email, String passwordHash, long ttlMs) {
        return fingerprintedToken(userId, email, passwordHash, TYPE_PASSWORD_RESET, ttlMs);
    }

    /** User id of a valid, unexpired reset token whose fingerprint still matches {@code currentPasswordHash}. */
    public Optional<UUID> resolvePasswordResetUser(String token, Function<UUID, String> currentPasswordHash) {
        return resolveFingerprinted(token, TYPE_PASSWORD_RESET, currentPasswordHash);
    }

    /** Proof that the password step of a two-factor sign-in passed; only redeemable together with a TOTP code. */
    public String generateMfaChallengeToken(UUID userId, String email, String passwordHash) {
        return fingerprintedToken(userId, email, passwordHash, TYPE_MFA_CHALLENGE, MFA_CHALLENGE_TTL_MS);
    }

    public Optional<UUID> resolveMfaChallengeUser(String token, Function<UUID, String> currentPasswordHash) {
        return resolveFingerprinted(token, TYPE_MFA_CHALLENGE, currentPasswordHash);
    }

    /** Long-lived signed token for one-click marketing unsubscribe links in email. */
    public String generateMarketingUnsubscribeToken(UUID userId, String email) {
        return typedToken(userId, email, TYPE_MARKETING_UNSUBSCRIBE, MARKETING_UNSUBSCRIBE_TTL_MS);
    }

    public Optional<UUID> resolveMarketingUnsubscribeUser(String token) {
        return resolveTypedUser(token, TYPE_MARKETING_UNSUBSCRIBE);
    }

    private String typedToken(UUID userId, String email, String type, long ttlMs) {
        Date now = new Date();
        return Jwts.builder()
                .subject(email)
                .claims(Map.of(
                        CLAIM_USER_ID, userId.toString(),
                        CLAIM_TOKEN_TYPE, type
                ))
                .issuedAt(now)
                .expiration(new Date(now.getTime() + ttlMs))
                .signWith(secretKey)
                .compact();
    }

    private Optional<UUID> resolveTypedUser(String token, String type) {
        Claims claims;
        try {
            claims = parseClaims(token);
        } catch (JwtException | IllegalArgumentException ex) {
            return Optional.empty();
        }
        if (!type.equals(claims.get(CLAIM_TOKEN_TYPE, String.class))) {
            return Optional.empty();
        }
        try {
            return Optional.of(UUID.fromString(claims.get(CLAIM_USER_ID, String.class)));
        } catch (IllegalArgumentException | NullPointerException ex) {
            return Optional.empty();
        }
    }

    private String fingerprintedToken(UUID userId, String email, String passwordHash, String type, long ttlMs) {
        Date now = new Date();
        return Jwts.builder()
                .subject(email)
                .claims(Map.of(
                        CLAIM_USER_ID, userId.toString(),
                        CLAIM_TOKEN_TYPE, type,
                        CLAIM_PASSWORD_FINGERPRINT, passwordFingerprint(passwordHash)
                ))
                .issuedAt(now)
                .expiration(new Date(now.getTime() + ttlMs))
                .signWith(secretKey)
                .compact();
    }

    private Optional<UUID> resolveFingerprinted(String token, String type, Function<UUID, String> currentPasswordHash) {
        Claims claims;
        try {
            claims = parseClaims(token);
        } catch (JwtException | IllegalArgumentException ex) {
            return Optional.empty();
        }
        if (!type.equals(claims.get(CLAIM_TOKEN_TYPE, String.class))) {
            return Optional.empty();
        }
        UUID userId;
        try {
            userId = UUID.fromString(claims.get(CLAIM_USER_ID, String.class));
        } catch (IllegalArgumentException | NullPointerException ex) {
            return Optional.empty();
        }
        String expected = claims.get(CLAIM_PASSWORD_FINGERPRINT, String.class);
        String current = currentPasswordHash.apply(userId);
        if (expected == null || current == null || !expected.equals(passwordFingerprint(current))) {
            return Optional.empty();
        }
        return Optional.of(userId);
    }

    private static String passwordFingerprint(String passwordHash) {
        return hashToken(passwordHash == null ? "" : passwordHash).substring(0, 16);
    }

    private static String hashToken(String token) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(token.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(hash);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 not available", e);
        }
    }
}
