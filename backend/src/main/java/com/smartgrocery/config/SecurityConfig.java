package com.smartgrocery.config;

import com.smartgrocery.security.InternalServiceAuthFilter;
import com.smartgrocery.security.JwtAuthFilter;
import lombok.RequiredArgsConstructor;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.config.annotation.authentication.configuration.AuthenticationConfiguration;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.UsernamePasswordAuthenticationFilter;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;

import java.util.List;

@Configuration
@EnableWebSecurity
@EnableMethodSecurity
@RequiredArgsConstructor
public class SecurityConfig {

    private final JwtAuthFilter jwtAuthFilter;
    private final InternalServiceAuthFilter internalServiceAuthFilter;
    private final AppProperties appProperties;

    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }

    @Bean
    public AuthenticationManager authenticationManager(AuthenticationConfiguration authConfig) throws Exception {
        return authConfig.getAuthenticationManager();
    }

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        http
            .cors(cors -> cors.configurationSource(corsConfigurationSource()))
            .csrf(AbstractHttpConfigurer::disable)
            .sessionManagement(session -> session.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(auth -> auth
                // Public auth endpoints
                .requestMatchers("/api/auth/**").permitAll()
                // Public catalogue browsing
                .requestMatchers(HttpMethod.GET, "/api/products/**", "/api/categories/**").permitAll()
                .requestMatchers(HttpMethod.GET, "/api/products/*/reviews").permitAll()
                // Public recommendation queries & read-only demo profile exploration
                .requestMatchers("/api/recommendations/**").permitAll()
                .requestMatchers(HttpMethod.GET, "/api/demo/profiles").permitAll()
                .requestMatchers(HttpMethod.POST, "/api/demo/recommendations").permitAll()
                .requestMatchers("/api/demo/simulate-purchase", "/api/demo/history").hasAnyRole("USER", "ADMIN")
                // AI Assistant & Chatbot endpoints (guest-safe browse/plan; confirm requires customer auth)
                .requestMatchers(
                    "/api/ai/chat",
                    "/api/ai/meal-to-cart/plan",
                    "/api/ai/assistant/capabilities",
                    "/api/ai/assistant/message",
                    "/api/ai/assistant/proposal/validate",
                    "/api/ai/assistant/reset"
                ).permitAll()
                // Razorpay server webhook (validated with HMAC webhook signature)
                .requestMatchers("/api/payments/razorpay/webhook").permitAll()
                // Internal API (accessed by Python AI service with secret header)
                .requestMatchers("/api/internal/**").hasRole("INTERNAL_SERVICE")
                // Admin dashboard and catalogue operations
                .requestMatchers("/api/admin/**", "/api/ai/assistant/metrics").hasRole("ADMIN")
                // Customer authenticated endpoints
                .requestMatchers("/api/cart/**", "/api/orders/**", "/api/payments/**",
                                 "/api/shopping-lists/**", "/api/reviews/**",
                                 "/api/ai/meal-to-cart/confirm-add",
                                 "/api/ai/assistant/proposal/confirm").hasAnyRole("USER", "ADMIN")
                .anyRequest().authenticated()
            )
            .addFilterBefore(internalServiceAuthFilter, UsernamePasswordAuthenticationFilter.class)
            .addFilterBefore(jwtAuthFilter, UsernamePasswordAuthenticationFilter.class);

        return http.build();
    }

    @Bean
    public CorsConfigurationSource corsConfigurationSource() {
        CorsConfiguration config = new CorsConfiguration();
        config.setAllowedOrigins(appProperties.getCors().getAllowedOrigins());
        config.setAllowedMethods(List.of("GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"));
        config.setAllowedHeaders(List.of("Authorization", "Content-Type", "X-Requested-With", "Accept", "Origin", "X-Internal-Secret"));
        config.setAllowCredentials(true);
        config.setMaxAge(3600L);

        UrlBasedCorsConfigurationSource source = new UrlBasedCorsConfigurationSource();
        source.registerCorsConfiguration("/**", config);
        return source;
    }
}
