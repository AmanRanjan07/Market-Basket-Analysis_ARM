package com.smartgrocery.config;

import jakarta.annotation.PostConstruct;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.env.Environment;
import org.springframework.core.env.Profiles;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.util.Set;

/**
 * Validates critical security configuration on startup so the application
 * fails securely rather than running with missing or known-compromised defaults.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class SecurityConfigurationValidator {

    private static final Set<String> INSECURE_DEFAULTS = Set.of(
            "404E635266556A586E3272357538782F413F4428472B4B6250645367566B5970",
            "smart_grocery_internal_secret_token_987654321",
            "rzp_webhook_secret_placeholder",
            "rzp_secret_placeholder",
            "change_me"
    );

    private final AppProperties appProperties;
    private final Environment environment;

    @PostConstruct
    public void validate() {
        boolean isTestProfile = environment.acceptsProfiles(Profiles.of("test"));

        String jwtSecret = safeTrim(appProperties.getJwt().getSecret());
        String internalSecret = safeTrim(appProperties.getInternal().getSecret());
        String rzpKeyId = safeTrim(appProperties.getRazorpay().getKeyId());

        if (!isTestProfile) {
            if (jwtSecret.isEmpty() || INSECURE_DEFAULTS.contains(jwtSecret)
                    || jwtSecret.getBytes(StandardCharsets.UTF_8).length < 32) {
                throw new IllegalStateException(
                        "JWT_SECRET must be configured with a strong secret (>= 32 bytes) and must not use a repository default.");
            }
            if (internalSecret.isEmpty() || INSECURE_DEFAULTS.contains(internalSecret) || internalSecret.length() < 16) {
                throw new IllegalStateException(
                        "INTERNAL_SERVICE_SECRET must be configured with a strong secret (>= 16 chars) and must not use a repository default.");
            }
        }

        boolean hasLiveOrNamedRazorpayKey = !rzpKeyId.isEmpty() && !rzpKeyId.startsWith("rzp_test_placeholder");
        if (appProperties.getRazorpay().isSimulationEnabled() && hasLiveOrNamedRazorpayKey) {
            throw new IllegalStateException(
                    "RAZORPAY_SIMULATION_ENABLED cannot be true when real Razorpay credentials are configured.");
        }
    }

    private String safeTrim(String val) {
        return val == null ? "" : val.trim();
    }
}
