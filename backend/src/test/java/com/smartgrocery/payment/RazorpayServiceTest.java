package com.smartgrocery.payment;

import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.config.AppProperties;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class RazorpayServiceTest {

    @Mock
    private AppProperties appProperties;

    @InjectMocks
    private RazorpayService razorpayService;

    private AppProperties.Razorpay razorpayConfig;

    @BeforeEach
    void setUp() {
        razorpayConfig = new AppProperties.Razorpay();
        razorpayConfig.setKeyId("rzp_test_placeholder");
        razorpayConfig.setKeySecret("test_only_secret_12345");
        razorpayConfig.setWebhookSecret("test_only_webhook_secret_12345");
        razorpayConfig.setSimulationEnabled(false);
    }

    @Test
    void testCreateRazorpayOrder_ExplicitSimulationEnabled() {
        razorpayConfig.setSimulationEnabled(true);
        when(appProperties.getRazorpay()).thenReturn(razorpayConfig);

        String orderId = razorpayService.createRazorpayOrder(new BigDecimal("500.00"), "INR", "ORD-123");
        assertNotNull(orderId);
        assertTrue(orderId.startsWith("order_sim_"));
    }

    @Test
    void testCreateRazorpayOrder_DisabledSimulationWithoutKeys_Throws() {
        razorpayConfig.setSimulationEnabled(false);
        when(appProperties.getRazorpay()).thenReturn(razorpayConfig);

        assertThrows(BadRequestException.class,
                () -> razorpayService.createRazorpayOrder(new BigDecimal("500.00"), "INR", "ORD-123"));
    }

    @Test
    void testVerifySignature_SimulationDisabled_RejectsTestSignature() {
        razorpayConfig.setSimulationEnabled(false);
        when(appProperties.getRazorpay()).thenReturn(razorpayConfig);

        boolean verified = razorpayService.verifySignature("order_sim_123", "pay_sim_456", "test_signature");
        assertFalse(verified);
    }

    @Test
    void testVerifySignature_SimulationEnabledWithLiveKeys_RejectsTestSignature() {
        razorpayConfig.setSimulationEnabled(true);
        razorpayConfig.setKeyId("rzp_test_RealMockKey123");
        when(appProperties.getRazorpay()).thenReturn(razorpayConfig);

        assertFalse(razorpayService.isSimulationActive());
        boolean verified = razorpayService.verifySignature("order_sim_123", "pay_sim_456", "test_signature");
        assertFalse(verified);
    }

    @Test
    void testVerifySignature_SimulationEnabledWithoutLiveKeys_AcceptsTestSignature() {
        razorpayConfig.setSimulationEnabled(true);
        when(appProperties.getRazorpay()).thenReturn(razorpayConfig);

        boolean verified = razorpayService.verifySignature("order_sim_123", "pay_sim_456", "test_signature");
        assertTrue(verified);
    }

    @Test
    void testVerifySignature_ValidHmac_Accepted() throws Exception {
        when(appProperties.getRazorpay()).thenReturn(razorpayConfig);
        String sig = hmacSha256("order_live_123|pay_live_456", "test_only_secret_12345");

        assertTrue(razorpayService.verifySignature("order_live_123", "pay_live_456", sig));
        assertFalse(razorpayService.verifySignature("order_live_123", "pay_live_456", "invalid_sig"));
    }

    @Test
    void testVerifyWebhookSignature_RejectsBlankAndPlaceholder() throws Exception {
        when(appProperties.getRazorpay()).thenReturn(razorpayConfig);
        String body = "{\"event\":\"payment.captured\"}";
        String validSig = hmacSha256(body, "test_only_webhook_secret_12345");

        assertTrue(razorpayService.verifyWebhookSignature(body, validSig));
        assertFalse(razorpayService.verifyWebhookSignature(body, ""));
        assertFalse(razorpayService.verifyWebhookSignature(body, null));

        razorpayConfig.setWebhookSecret("rzp_webhook_secret_placeholder");
        assertFalse(razorpayService.verifyWebhookSignature(body, validSig));
    }

    private String hmacSha256(String data, String secret) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        byte[] bytes = mac.doFinal(data.getBytes(StandardCharsets.UTF_8));
        StringBuilder sb = new StringBuilder();
        for (byte b : bytes) {
            sb.append(String.format("%02x", b));
        }
        return sb.toString();
    }
}
