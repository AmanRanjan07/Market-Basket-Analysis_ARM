package com.smartgrocery.config;

import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Profile;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

/**
 * Isolated test/demo-profile-only admin fixture initializer.
 * Active strictly when profile=test or profile=demo AND app.test-admin.seed-enabled=true
 * with explicit runtime credentials (never active in dev/prod profiles).
 */
@Slf4j
@Component
@Profile({"test", "demo"})
@ConditionalOnProperty(name = "app.test-admin.seed-enabled", havingValue = "true")
@RequiredArgsConstructor
public class TestAdminInitializer implements ApplicationRunner {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;

    @Value("${app.test-admin.email:}")
    private String testAdminEmail;

    @Value("${app.test-admin.password:}")
    private String testAdminPassword;

    @Override
    public void run(ApplicationArguments args) {
        if (testAdminEmail == null || testAdminEmail.isBlank()
                || testAdminPassword == null || testAdminPassword.isBlank()) {
            log.warn("TestAdminInitializer enabled but runtime test-admin email/password not set; skipping seed.");
            return;
        }
        String normalizedEmail = testAdminEmail.trim().toLowerCase();
        userRepository.findByEmail(normalizedEmail).ifPresentOrElse(existing -> {
            if (!"ROLE_ADMIN".equals(existing.getRole())) {
                existing.setRole("ROLE_ADMIN");
                userRepository.save(existing);
            }
        }, () -> {
            User admin = User.builder()
                    .name("BasketIQ Administrator")
                    .email(normalizedEmail)
                    .passwordHash(passwordEncoder.encode(testAdminPassword))
                    .role("ROLE_ADMIN")
                    .build();
            userRepository.save(admin);
            log.info("Seeded isolated H2 test admin account for verified ROLE_ADMIN browser session.");
        });
    }
}
