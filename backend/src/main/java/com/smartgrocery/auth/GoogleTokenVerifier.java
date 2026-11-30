package com.smartgrocery.auth;

/**
 * Verified claims extracted from a cryptographically validated Google ID token.
 */
public interface GoogleTokenVerifier {

    record VerifiedGoogleUser(
            String subject,
            String email,
            boolean emailVerified,
            String name
    ) {}

    VerifiedGoogleUser verify(String idToken);
}
