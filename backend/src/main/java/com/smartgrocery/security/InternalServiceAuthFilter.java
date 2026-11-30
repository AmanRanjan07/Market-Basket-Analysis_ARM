package com.smartgrocery.security;

import com.smartgrocery.config.AppProperties;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.List;

@Slf4j
@Component
@RequiredArgsConstructor
public class InternalServiceAuthFilter extends OncePerRequestFilter {

    private static final String INSECURE_DEFAULT = "smart_grocery_internal_secret_token_987654321";

    private final AppProperties appProperties;

    @Override
    protected void doFilterInternal(HttpServletRequest request,
                                    HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {
        String path = request.getRequestURI();

        if (path.startsWith("/api/internal")) {
            String internalSecret = request.getHeader("X-Internal-Secret");
            String configuredSecret = appProperties.getInternal().getSecret();

            boolean configuredValid = configuredSecret != null
                    && !configuredSecret.isBlank()
                    && !INSECURE_DEFAULT.equals(configuredSecret.trim());

            if (!configuredValid) {
                log.error("Internal endpoint called while INTERNAL_SERVICE_SECRET is unconfigured");
                response.setStatus(HttpServletResponse.SC_SERVICE_UNAVAILABLE);
                response.setContentType("application/json");
                response.getWriter().write("{\"success\":false,\"message\":\"Internal service authentication is not configured\"}");
                return;
            }

            if (internalSecret != null && !internalSecret.isBlank()
                    && MessageDigest.isEqual(
                            internalSecret.trim().getBytes(StandardCharsets.UTF_8),
                            configuredSecret.trim().getBytes(StandardCharsets.UTF_8))) {
                // Authenticate as internal trusted service principal
                UsernamePasswordAuthenticationToken authentication =
                        new UsernamePasswordAuthenticationToken("internal-ai-service", null,
                                List.of(new SimpleGrantedAuthority("ROLE_INTERNAL_SERVICE")));
                SecurityContextHolder.getContext().setAuthentication(authentication);
            } else {
                log.warn("Unauthorized access attempt to internal endpoint: {}", path);
                response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
                response.setContentType("application/json");
                response.getWriter().write("{\"success\":false,\"message\":\"Unauthorized internal service access\"}");
                return;
            }
        }

        filterChain.doFilter(request, response);
    }
}
