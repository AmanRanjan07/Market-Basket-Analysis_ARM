package com.smartgrocery.auth;

import com.smartgrocery.common.BadRequestException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtException;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.stereotype.Component;

import java.time.Instant;
import java.util.List;
import java.util.Set;

/**
 * Validates Google OAuth 2.0 / OIDC ID tokens using Google's JWKs (RS256 signature + exp),
 * issuer allowlist, audience binding, and verified email claims.
 */
@Slf4j
@Component
public class NimbusGoogleTokenVerifier implements GoogleTokenVerifier {

    private static final String GOOGLE_JWK_SET_URI = "https://www.googleapis.com/oauth2/v3/certs";
    private static final Set<String> VALID_ISSUERS = Set.of("https://accounts.google.com", "accounts.google.com");

    private final String googleClientId;
    private final JwtDecoder jwtDecoder;

    public NimbusGoogleTokenVerifier(
            @Value("${spring.security.oauth2.client.registration.google.client-id:}") String googleClientId) {
        this.googleClientId = googleClientId == null ? "" : googleClientId.trim();
        this.jwtDecoder = NimbusJwtDecoder.withJwkSetUri(GOOGLE_JWK_SET_URI).build();
    }

    @Override
    public VerifiedGoogleUser verify(String idToken) {
        if (idToken == null || idToken.isBlank()) {
            throw new BadRequestException("Google credential token is required.");
        }
        if (googleClientId.isEmpty() || googleClientId.startsWith("your-google-client-id")) {
            throw new BadRequestException("Google OAuth client ID is not configured on the server.");
        }

        final Jwt jwt;
        try {
            jwt = jwtDecoder.decode(idToken);
        } catch (JwtException ex) {
            log.warn("Rejected invalid Google ID token: {}", ex.getMessage());
            throw new BadRequestException("Invalid or expired Google ID token.");
        }

        String issuer = jwt.getIssuer() != null ? jwt.getIssuer().toString() : jwt.getClaimAsString("iss");
        if (issuer == null || !VALID_ISSUERS.contains(issuer)) {
            throw new BadRequestException("Invalid Google token issuer.");
        }

        List<String> audiences = jwt.getAudience();
        if (audiences == null || !audiences.contains(googleClientId)) {
            throw new BadRequestException("Google token audience mismatch.");
        }

        Instant expiresAt = jwt.getExpiresAt();
        if (expiresAt == null || !expiresAt.isAfter(Instant.now())) {
            throw new BadRequestException("Google token has expired.");
        }

        String sub = jwt.getSubject();
        String email = jwt.getClaimAsString("email");
        Boolean emailVerified = jwt.getClaim("email_verified");

        if (sub == null || sub.isBlank() || email == null || email.isBlank()) {
            throw new BadRequestException("Google token missing required identity claims.");
        }
        if (!Boolean.TRUE.equals(emailVerified)) {
            throw new BadRequestException("Google email is not verified.");
        }

        String name = jwt.getClaimAsString("name");
        if (name == null || name.isBlank()) {
            name = email.split("@")[0];
        }

        return new VerifiedGoogleUser(sub, email.trim().toLowerCase(), true, name.trim());
    }
}
