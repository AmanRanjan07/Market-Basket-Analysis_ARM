package com.smartgrocery.auth;

import com.smartgrocery.auth.dto.AuthResponse;
import com.smartgrocery.auth.dto.ChangePasswordRequest;
import com.smartgrocery.auth.dto.GoogleOAuthRequest;
import com.smartgrocery.auth.dto.LoginRequest;
import com.smartgrocery.auth.dto.RegisterRequest;
import com.smartgrocery.cart.Cart;
import com.smartgrocery.cart.CartRepository;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.security.JwtUtils;
import com.smartgrocery.user.OAuthAccount;
import com.smartgrocery.user.OAuthAccountRepository;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class AuthServiceTest {

    @Mock
    private UserRepository userRepository;

    @Mock
    private OAuthAccountRepository oauthAccountRepository;

    @Mock
    private CartRepository cartRepository;

    @Mock
    private PasswordEncoder passwordEncoder;

    @Mock
    private JwtUtils jwtUtils;

    @Mock
    private GoogleTokenVerifier googleTokenVerifier;

    @InjectMocks
    private AuthService authService;

    private User sampleUser;

    @BeforeEach
    void setUp() {
        sampleUser = User.builder()
                .id(1L)
                .name("Test User")
                .email("test@example.com")
                .passwordHash("hashed_pw")
                .role("ROLE_USER")
                .build();
    }

    @Test
    void testChangePassword_Success() {
        ChangePasswordRequest request = new ChangePasswordRequest();
        request.setCurrentPassword("OldSecret@123");
        request.setNewPassword("NewSecretPassword123");

        when(userRepository.findById(1L)).thenReturn(Optional.of(sampleUser));
        when(passwordEncoder.matches("OldSecret@123", "hashed_pw")).thenReturn(true);
        when(passwordEncoder.encode("NewSecretPassword123")).thenReturn("new_hashed_pw");

        com.smartgrocery.security.UserPrincipal principal = com.smartgrocery.security.UserPrincipal.create(sampleUser);
        authService.changePassword(principal, request);

        verify(userRepository, times(1)).save(sampleUser);
        assertEquals("new_hashed_pw", sampleUser.getPasswordHash());
    }

    @Test
    void testRegister_Success() {
        RegisterRequest request = RegisterRequest.builder()
                .name("Test User")
                .email("test@example.com")
                .password("Password123")
                .build();

        when(userRepository.existsByEmail("test@example.com")).thenReturn(false);
        when(passwordEncoder.encode("Password123")).thenReturn("hashed_pw");
        when(userRepository.save(any(User.class))).thenReturn(sampleUser);
        when(cartRepository.save(any(Cart.class))).thenReturn(new Cart());
        when(jwtUtils.generateToken(1L, "test@example.com", "ROLE_USER")).thenReturn("mock_token");

        AuthResponse response = authService.register(request);

        assertNotNull(response);
        assertEquals("mock_token", response.getToken());
        assertEquals("test@example.com", response.getUser().getEmail());
        verify(cartRepository, times(1)).save(any(Cart.class));
    }

    @Test
    void testRegister_DuplicateEmail_ThrowsBadRequest() {
        RegisterRequest request = RegisterRequest.builder()
                .name("Test User")
                .email("test@example.com")
                .password("Password123")
                .build();

        when(userRepository.existsByEmail("test@example.com")).thenReturn(true);

        assertThrows(BadRequestException.class, () -> authService.register(request));
    }

    @Test
    void testLogin_Success() {
        LoginRequest request = LoginRequest.builder()
                .email("test@example.com")
                .password("Password123")
                .build();

        when(userRepository.findByEmail("test@example.com")).thenReturn(Optional.of(sampleUser));
        when(passwordEncoder.matches("Password123", "hashed_pw")).thenReturn(true);
        when(jwtUtils.generateToken(1L, "test@example.com", "ROLE_USER")).thenReturn("mock_token");

        AuthResponse response = authService.login(request);

        assertNotNull(response);
        assertEquals("mock_token", response.getToken());
    }

    @Test
    void testLogin_InvalidPassword_ThrowsBadCredentials() {
        LoginRequest request = LoginRequest.builder()
                .email("test@example.com")
                .password("WrongPassword")
                .build();

        when(userRepository.findByEmail("test@example.com")).thenReturn(Optional.of(sampleUser));
        when(passwordEncoder.matches("WrongPassword", "hashed_pw")).thenReturn(false);

        assertThrows(BadCredentialsException.class, () -> authService.login(request));
    }

    @Test
    void testGoogleLogin_Success_LinksNewUser() {
        GoogleOAuthRequest request = new GoogleOAuthRequest();
        request.setCredential("valid-mock-id-token");

        when(googleTokenVerifier.verify("valid-mock-id-token")).thenReturn(
                new GoogleTokenVerifier.VerifiedGoogleUser("google-sub-123", "oauth@example.com", true, "OAuth User")
        );
        when(oauthAccountRepository.findByProviderAndProviderSubject("GOOGLE", "google-sub-123")).thenReturn(Optional.empty());
        when(userRepository.findByEmail("oauth@example.com")).thenReturn(Optional.empty());
        User saved = User.builder().id(9L).name("OAuth User").email("oauth@example.com").role("ROLE_USER").build();
        when(userRepository.save(any(User.class))).thenReturn(saved);
        when(jwtUtils.generateToken(9L, "oauth@example.com", "ROLE_USER")).thenReturn("oauth_jwt");

        AuthResponse response = authService.googleLogin(request);

        assertEquals("oauth_jwt", response.getToken());
        verify(oauthAccountRepository, times(1)).save(any(OAuthAccount.class));
        verify(cartRepository, times(1)).save(any(Cart.class));
    }

    @Test
    void testGoogleLogin_UnverifiedEmail_Rejected() {
        GoogleOAuthRequest request = new GoogleOAuthRequest();
        request.setCredential("unverified-email-token");

        when(googleTokenVerifier.verify("unverified-email-token")).thenReturn(
                new GoogleTokenVerifier.VerifiedGoogleUser("google-sub-999", "unverified@example.com", false, "User")
        );

        assertThrows(BadRequestException.class, () -> authService.googleLogin(request));
        verify(userRepository, never()).save(any());
    }

    @Test
    void testGoogleLogin_AudienceMismatchRejected() {
        GoogleOAuthRequest request = new GoogleOAuthRequest();
        request.setCredential("wrong-aud-token");

        when(googleTokenVerifier.verify("wrong-aud-token"))
                .thenThrow(new BadRequestException("Google token audience mismatch."));

        assertThrows(BadRequestException.class, () -> authService.googleLogin(request));
    }
}
