package com.smartgrocery.auth;

import com.smartgrocery.auth.dto.*;
import com.smartgrocery.cart.Cart;
import com.smartgrocery.cart.CartRepository;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.common.ResourceNotFoundException;
import com.smartgrocery.security.JwtUtils;
import com.smartgrocery.security.UserPrincipal;
import com.smartgrocery.user.OAuthAccount;
import com.smartgrocery.user.OAuthAccountRepository;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Optional;

@Slf4j
@Service
@RequiredArgsConstructor
public class AuthService {

    private final UserRepository userRepository;
    private final OAuthAccountRepository oauthAccountRepository;
    private final CartRepository cartRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtUtils jwtUtils;
    private final GoogleTokenVerifier googleTokenVerifier;

    @Transactional
    public AuthResponse register(RegisterRequest request) {
        String normalizedEmail = request.getEmail().trim().toLowerCase();

        if (userRepository.existsByEmail(normalizedEmail)) {
            throw new BadRequestException("An account with this email already exists.");
        }

        User user = User.builder()
                .name(request.getName().trim())
                .email(normalizedEmail)
                .passwordHash(passwordEncoder.encode(request.getPassword()))
                .role("ROLE_USER")
                .build();

        User savedUser = userRepository.save(user);

        // Initialize user shopping cart
        Cart cart = Cart.builder()
                .user(savedUser)
                .build();
        cartRepository.save(cart);

        String token = jwtUtils.generateToken(savedUser.getId(), savedUser.getEmail(), savedUser.getRole());

        return AuthResponse.builder()
                .token(token)
                .tokenType("Bearer")
                .user(mapToDto(savedUser))
                .build();
    }

    @Transactional(readOnly = true)
    public AuthResponse login(LoginRequest request) {
        String normalizedEmail = request.getEmail().trim().toLowerCase();

        User user = userRepository.findByEmail(normalizedEmail)
                .orElseThrow(() -> new BadCredentialsException("Invalid email or password."));

        if (user.getPasswordHash() == null || !passwordEncoder.matches(request.getPassword(), user.getPasswordHash())) {
            throw new BadCredentialsException("Invalid email or password.");
        }

        String token = jwtUtils.generateToken(user.getId(), user.getEmail(), user.getRole());

        return AuthResponse.builder()
                .token(token)
                .tokenType("Bearer")
                .user(mapToDto(user))
                .build();
    }

    @Transactional
    public AuthResponse googleLogin(GoogleOAuthRequest request) {
        GoogleTokenVerifier.VerifiedGoogleUser verified = googleTokenVerifier.verify(request.getCredential());

        String sub = verified.subject();
        String email = verified.email();
        String name = verified.name();

        if (!verified.emailVerified()) {
            throw new BadRequestException("Google email is not verified.");
        }

        // Check if OAuth account link exists
        Optional<OAuthAccount> existingOAuth = oauthAccountRepository.findByProviderAndProviderSubject("GOOGLE", sub);
        User user;

        if (existingOAuth.isPresent()) {
            user = existingOAuth.get().getUser();
        } else {
            // Check if user already exists with this email
            Optional<User> existingUser = userRepository.findByEmail(email);
            if (existingUser.isPresent()) {
                user = existingUser.get();
            } else {
                user = User.builder()
                        .name(name)
                        .email(email)
                        .role("ROLE_USER")
                        .build();
                user = userRepository.save(user);

                Cart cart = Cart.builder().user(user).build();
                cartRepository.save(cart);
            }

            // Create OAuthAccount link
            OAuthAccount oauthAccount = OAuthAccount.builder()
                    .user(user)
                    .provider("GOOGLE")
                    .providerSubject(sub)
                    .build();
            oauthAccountRepository.save(oauthAccount);
        }

        String token = jwtUtils.generateToken(user.getId(), user.getEmail(), user.getRole());

        return AuthResponse.builder()
                .token(token)
                .tokenType("Bearer")
                .user(mapToDto(user))
                .build();
    }

    @Transactional(readOnly = true)
    public UserDto getCurrentUser(UserPrincipal principal) {
        User user = userRepository.findById(principal.getId())
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
        return mapToDto(user);
    }

    @Transactional
    public void changePassword(UserPrincipal principal, ChangePasswordRequest request) {
        User user = userRepository.findById(principal.getId())
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));

        if (user.getPasswordHash() != null && !passwordEncoder.matches(request.getCurrentPassword(), user.getPasswordHash())) {
            throw new BadRequestException("Current password does not match");
        }

        user.setPasswordHash(passwordEncoder.encode(request.getNewPassword()));
        userRepository.save(user);
    }

    private UserDto mapToDto(User user) {
        return UserDto.builder()
                .id(user.getId())
                .name(user.getName())
                .email(user.getEmail())
                .role(user.getRole())
                .build();
    }
}
