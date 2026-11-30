package com.smartgrocery.payment;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.config.AppProperties;
import com.smartgrocery.order.OrderService;
import com.smartgrocery.order.dto.OrderDto;
import com.smartgrocery.payment.dto.RazorpayVerifyRequest;
import com.smartgrocery.security.UserPrincipal;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Map;

@Slf4j
@RestController
@RequestMapping("/api/payments/razorpay")
@RequiredArgsConstructor
public class PaymentController {

    private final OrderService orderService;
    private final RazorpayService razorpayService;
    private final WebhookEventRepository webhookEventRepository;
    private final AppProperties appProperties;
    private final ObjectMapper objectMapper = new ObjectMapper();

    @GetMapping("/config")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getCheckoutConfig() {
        boolean sim = razorpayService.isSimulationActive();
        String publicKeyId = razorpayService.hasRealGatewayCredentials()
                ? appProperties.getRazorpay().getKeyId()
                : "";
        return ResponseEntity.ok(ApiResponse.success(Map.of(
                "simulationMode", sim,
                "keyId", publicKeyId
        )));
    }

    @PostMapping("/verify")
    public ResponseEntity<ApiResponse<OrderDto>> verifyPayment(
            @AuthenticationPrincipal UserPrincipal principal,
            @Valid @RequestBody RazorpayVerifyRequest request
    ) {
        OrderDto order = orderService.verifyPayment(principal.getId(), request);
        return ResponseEntity.ok(ApiResponse.success(order, "Payment verified successfully. Order confirmed!"));
    }

    @PostMapping("/webhook")
    public ResponseEntity<String> handleWebhook(
            @RequestHeader(value = "X-Razorpay-Signature", required = false) String signature,
            @RequestHeader(value = "X-Razorpay-Event-Id", required = false) String headerEventId,
            @RequestBody String payload
    ) {
        if (signature == null || signature.isBlank()) {
            log.warn("Rejected Razorpay webhook with missing signature header");
            return ResponseEntity.status(HttpStatus.BAD_REQUEST).body("Missing signature");
        }

        if (!razorpayService.verifyWebhookSignature(payload, signature)) {
            log.warn("Rejected Razorpay webhook with invalid signature");
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body("Invalid signature");
        }

        final JsonNode root;
        try {
            root = objectMapper.readTree(payload);
        } catch (Exception e) {
            log.warn("Rejected malformed Razorpay webhook payload");
            return ResponseEntity.badRequest().body("Malformed JSON payload");
        }

        String event = root.path("event").asText("");
        if (event.isBlank()) {
            return ResponseEntity.badRequest().body("Missing event type");
        }

        String eventId = (headerEventId != null && !headerEventId.isBlank())
                ? headerEventId.trim()
                : root.path("id").asText("");
        if (eventId.isBlank()) {
            eventId = "sha256_" + sha256Hex(payload).substring(0, 32);
        }

        if (webhookEventRepository.existsByEventId(eventId)) {
            log.info("Duplicate webhook event ignored: eventId={}", eventId);
            return ResponseEntity.ok("Already processed");
        }

        log.info("Processing verified Razorpay webhook eventType={} eventId={}", event, eventId);

        WebhookEvent webhookEvent = WebhookEvent.builder()
                .eventId(eventId)
                .eventType(event)
                .payload("[REDACTED_VERIFIED_EVENT]")
                .processed(true)
                .build();
        webhookEventRepository.save(webhookEvent);

        if ("payment.captured".equals(event)) {
            JsonNode paymentEntity = root.path("payload").path("payment").path("entity");
            String orderId = paymentEntity.path("order_id").asText("");
            String paymentId = paymentEntity.path("id").asText("");
            Long amountPaise = paymentEntity.has("amount") && paymentEntity.get("amount").isNumber()
                    ? paymentEntity.get("amount").asLong() : null;
            String currency = paymentEntity.path("currency").asText("");
            orderService.handleWebhookPaymentCaptured(orderId, paymentId, amountPaise, currency);
        } else if ("payment.failed".equals(event)) {
            JsonNode paymentEntity = root.path("payload").path("payment").path("entity");
            String orderId = paymentEntity.path("order_id").asText("");
            orderService.handleWebhookPaymentFailed(orderId);
        }

        return ResponseEntity.ok("Webhook processed");
    }

    private String sha256Hex(String input) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] digest = md.digest(input.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : digest) {
                sb.append(String.format("%02x", b));
            }
            return sb.toString();
        } catch (Exception e) {
            return String.valueOf(input.hashCode());
        }
    }
}
