package com.smartgrocery.payment;

import com.razorpay.RazorpayClient;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.config.AppProperties;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.json.JSONObject;
import org.springframework.stereotype.Service;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.UUID;

@Slf4j
@Service
@RequiredArgsConstructor
public class RazorpayService {

    private static final String PLACEHOLDER_KEY_PREFIX = "rzp_test_placeholder";
    private static final String PLACEHOLDER_SECRET = "rzp_secret_placeholder";
    private static final String PLACEHOLDER_WEBHOOK_SECRET = "rzp_webhook_secret_placeholder";

    private final AppProperties appProperties;

    public boolean hasRealGatewayCredentials() {
        String keyId = safeTrim(appProperties.getRazorpay().getKeyId());
        String keySecret = safeTrim(appProperties.getRazorpay().getKeySecret());
        return !keyId.isEmpty()
                && !keyId.startsWith(PLACEHOLDER_KEY_PREFIX)
                && !keySecret.isEmpty()
                && !PLACEHOLDER_SECRET.equals(keySecret);
    }

    public boolean isSimulationActive() {
        return appProperties.getRazorpay().isSimulationEnabled() && !hasRealGatewayCredentials();
    }

    public String createRazorpayOrder(BigDecimal amount, String currency, String receipt) {
        String keyId = safeTrim(appProperties.getRazorpay().getKeyId());
        String keySecret = safeTrim(appProperties.getRazorpay().getKeySecret());

        int amountInPaise = amount.multiply(BigDecimal.valueOf(100)).intValue();

        if (hasRealGatewayCredentials()) {
            try {
                RazorpayClient razorpay = new RazorpayClient(keyId, keySecret);
                JSONObject orderRequest = new JSONObject();
                orderRequest.put("amount", amountInPaise);
                orderRequest.put("currency", currency);
                orderRequest.put("receipt", receipt);
                orderRequest.put("payment_capture", 1);

                com.razorpay.Order order = razorpay.orders.create(orderRequest);
                return order.get("id");
            } catch (Exception ex) {
                log.error("Failed to create live Razorpay order: {}", ex.getMessage());
                throw new BadRequestException("Razorpay order creation failed.");
            }
        } else if (isSimulationActive()) {
            log.info("Creating simulated Razorpay order in explicit simulation mode for receipt {}", receipt);
            return "order_sim_" + UUID.randomUUID().toString().replace("-", "").substring(0, 14);
        } else {
            throw new BadRequestException("Payment gateway credentials are not configured.");
        }
    }

    public boolean verifySignature(String razorpayOrderId, String razorpayPaymentId, String signature) {
        if (razorpayOrderId == null || razorpayOrderId.isBlank()
                || razorpayPaymentId == null || razorpayPaymentId.isBlank()
                || signature == null || signature.isBlank()) {
            return false;
        }

        // Simulation signatures are ONLY permitted when explicit simulation mode is active without live credentials
        if (isSimulationActive()
                && razorpayOrderId.startsWith("order_sim_")
                && "test_signature".equals(signature)) {
            return true;
        }

        String keySecret = safeTrim(appProperties.getRazorpay().getKeySecret());
        if (keySecret.isEmpty() || PLACEHOLDER_SECRET.equals(keySecret)) {
            return false;
        }

        String data = razorpayOrderId + "|" + razorpayPaymentId;
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            SecretKeySpec secretKey = new SecretKeySpec(keySecret.getBytes(StandardCharsets.UTF_8), "HmacSHA256");
            mac.init(secretKey);
            byte[] hmacBytes = mac.doFinal(data.getBytes(StandardCharsets.UTF_8));

            StringBuilder hex = new StringBuilder();
            for (byte b : hmacBytes) {
                hex.append(String.format("%02x", b));
            }

            return MessageDigest.isEqual(hex.toString().getBytes(StandardCharsets.UTF_8),
                                         signature.getBytes(StandardCharsets.UTF_8));
        } catch (Exception e) {
            log.error("Error verifying Razorpay signature: {}", e.getMessage());
            return false;
        }
    }

    public boolean verifyWebhookSignature(String requestBody, String webhookSignature) {
        if (requestBody == null || webhookSignature == null || webhookSignature.isBlank()) {
            return false;
        }
        String webhookSecret = safeTrim(appProperties.getRazorpay().getWebhookSecret());
        if (webhookSecret.isEmpty() || PLACEHOLDER_WEBHOOK_SECRET.equals(webhookSecret)) {
            return false;
        }
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            SecretKeySpec secretKey = new SecretKeySpec(webhookSecret.getBytes(StandardCharsets.UTF_8), "HmacSHA256");
            mac.init(secretKey);
            byte[] hmacBytes = mac.doFinal(requestBody.getBytes(StandardCharsets.UTF_8));

            StringBuilder hex = new StringBuilder();
            for (byte b : hmacBytes) {
                hex.append(String.format("%02x", b));
            }

            return MessageDigest.isEqual(hex.toString().getBytes(StandardCharsets.UTF_8),
                                         webhookSignature.trim().getBytes(StandardCharsets.UTF_8));
        } catch (Exception e) {
            log.error("Error verifying Razorpay webhook signature: {}", e.getMessage());
            return false;
        }
    }

    private String safeTrim(String s) {
        return s == null ? "" : s.trim();
    }
}
