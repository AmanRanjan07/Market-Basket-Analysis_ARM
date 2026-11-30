package com.smartgrocery.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.smartgrocery.cart.CartService;
import com.smartgrocery.cart.dto.AddToCartRequest;
import com.smartgrocery.cart.dto.CartDto;
import com.smartgrocery.cart.dto.CartItemDto;
import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.security.UserPrincipal;
import jakarta.servlet.http.HttpServletRequest;
import lombok.Data;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/ai")
@RequiredArgsConstructor
public class AiController {

    private final AiServiceProxy aiServiceProxy;
    private final CartService cartService;
    private final ProductRepository productRepository;

    // Bounded idempotency cache against duplicate confirm clicks (key = userId:proposalId:itemsHash)
    private final Map<String, Long> recentProposalConfirmations = new ConcurrentHashMap<>();

    @PostMapping("/chat")
    public ResponseEntity<ApiResponse<JsonNode>> chat(
            @AuthenticationPrincipal UserPrincipal principal,
            @RequestBody Map<String, Object> request
    ) {
        Map<String, Object> payload = new HashMap<>(request);
        if (principal != null) {
            payload.put("userId", principal.getId());
        } else {
            payload.remove("userId");
        }
        JsonNode response = aiServiceProxy.forwardChat(payload);
        return ResponseEntity.ok(ApiResponse.success(response));
    }

    @PostMapping("/meal-to-cart/plan")
    public ResponseEntity<ApiResponse<JsonNode>> planMeal(
            @AuthenticationPrincipal UserPrincipal principal,
            @RequestBody Map<String, Object> request
    ) {
        Map<String, Object> payload = new HashMap<>(request);
        if (principal != null) {
            payload.put("userId", principal.getId());
        } else {
            payload.remove("userId");
        }
        JsonNode response = aiServiceProxy.forwardMealPlan(payload);
        return ResponseEntity.ok(ApiResponse.success(response));
    }

    @GetMapping("/assistant/capabilities")
    public ResponseEntity<ApiResponse<JsonNode>> getAssistantCapabilities() {
        JsonNode response = aiServiceProxy.getAssistantGet("/assistant/capabilities");
        if (response == null) {
            throw new BadRequestException("Assistant capability discovery is temporarily unavailable.");
        }
        return ResponseEntity.ok(ApiResponse.success(response));
    }

    @GetMapping("/assistant/metrics")
    public ResponseEntity<ApiResponse<JsonNode>> getAssistantMetrics() {
        JsonNode response = aiServiceProxy.getAssistantGet("/assistant/metrics");
        if (response == null) {
            throw new BadRequestException("Assistant observability metrics are temporarily unavailable.");
        }
        return ResponseEntity.ok(ApiResponse.success(response));
    }

    @PostMapping("/assistant/message")
    public ResponseEntity<ApiResponse<JsonNode>> sendAssistantMessage(
            @AuthenticationPrincipal UserPrincipal principal,
            HttpServletRequest httpRequest,
            @RequestBody Map<String, Object> request
    ) {
        Map<String, Object> payload = new HashMap<>(request);
        // Never allow clients to spoof customer identity, scope, or internal userId
        payload.remove("userId");
        payload.remove("customerId");
        payload.remove("customerScope");

        String scope = resolveVerifiedScope(principal, httpRequest);
        payload.put("customerScope", scope);

        if (principal != null) {
            payload.put("customerId", "app_user:" + principal.getId());
            List<String> cartSkus = resolveAuthenticatedCartSkus(principal.getId());
            if (!cartSkus.isEmpty()) {
                payload.put("cartSkus", cartSkus);
            }
        }

        JsonNode response = aiServiceProxy.forwardAssistantPost("/assistant/message", payload);
        return ResponseEntity.ok(ApiResponse.success(response));
    }

    @PostMapping("/assistant/proposal/validate")
    public ResponseEntity<ApiResponse<JsonNode>> validateProposal(
            @RequestBody Map<String, Object> request
    ) {
        Map<String, Object> payload = new HashMap<>(request);
        JsonNode response = aiServiceProxy.forwardAssistantPost("/assistant/proposal/validate", payload);
        return ResponseEntity.ok(ApiResponse.success(response));
    }

    @PostMapping("/assistant/reset")
    public ResponseEntity<ApiResponse<JsonNode>> resetConversation(
            @AuthenticationPrincipal UserPrincipal principal,
            HttpServletRequest httpRequest,
            @RequestBody(required = false) Map<String, Object> request
    ) {
        Map<String, Object> payload = new HashMap<>();
        if (request != null && request.get("sessionId") != null) {
            payload.put("sessionId", String.valueOf(request.get("sessionId")));
        }
        payload.put("customerScope", resolveVerifiedScope(principal, httpRequest));
        JsonNode response = aiServiceProxy.forwardAssistantPost("/assistant/reset", payload);
        return ResponseEntity.ok(ApiResponse.success(response));
    }

    @Data
    public static class ConfirmAddRequest {
        private String proposalId;
        private List<AddToCartRequest> items;
    }

    @PostMapping({"/meal-to-cart/confirm-add", "/assistant/proposal/confirm"})
    public ResponseEntity<ApiResponse<CartDto>> confirmAddToBasket(
            @AuthenticationPrincipal UserPrincipal principal,
            @RequestBody ConfirmAddRequest request
    ) {
        if (request == null || request.getItems() == null || request.getItems().isEmpty()) {
            throw new BadRequestException("No items selected to add to cart.");
        }

        // Aggregate duplicate productId requests cleanly and validate against live database
        Map<Long, Integer> aggregatedQty = new LinkedHashMap<>();
        for (AddToCartRequest item : request.getItems()) {
            if (item == null || item.getProductId() == null || item.getQuantity() == null || item.getQuantity() <= 0) {
                throw new BadRequestException("Each selected item must specify a valid productId and positive quantity.");
            }
            aggregatedQty.merge(item.getProductId(), item.getQuantity(), Integer::sum);
        }

        String dedupKey = buildIdempotencyKey(principal.getId(), request.getProposalId(), aggregatedQty);
        pruneOldIdempotencyEntries();
        if (dedupKey != null) {
            Long prevEpochMs = recentProposalConfirmations.get(dedupKey);
            if (prevEpochMs != null && Instant.now().toEpochMilli() - prevEpochMs < 8000L) {
                CartDto currentCart = cartService.getCart(principal.getId());
                return ResponseEntity.ok(ApiResponse.success(currentCart, "Proposal already confirmed into your basket."));
            }
        }

        // Strict live product existence, active flag, and stock check before mutating cart
        for (Map.Entry<Long, Integer> entry : aggregatedQty.entrySet()) {
            Product product = productRepository.findById(entry.getKey())
                    .orElseThrow(() -> new BadRequestException("Proposed product is unavailable (id=" + entry.getKey() + ")."));
            if (!Boolean.TRUE.equals(product.getActive())) {
                throw new BadRequestException("Product '" + product.getName() + "' is currently inactive.");
            }
            if (product.getStockQuantity() == null || product.getStockQuantity() < entry.getValue()) {
                throw new BadRequestException(
                        "Insufficient stock for '" + product.getName() + "'. Available: " +
                        (product.getStockQuantity() != null ? product.getStockQuantity() : 0)
                );
            }
        }

        for (Map.Entry<Long, Integer> entry : aggregatedQty.entrySet()) {
            AddToCartRequest addReq = new AddToCartRequest();
            addReq.setProductId(entry.getKey());
            addReq.setQuantity(entry.getValue());
            cartService.addToCart(principal.getId(), addReq);
        }

        if (dedupKey != null) {
            recentProposalConfirmations.put(dedupKey, Instant.now().toEpochMilli());
        }

        CartDto updatedCart = cartService.getCart(principal.getId());
        return ResponseEntity.ok(ApiResponse.success(updatedCart, "Verified basket items added to your cart successfully!"));
    }

    private List<String> resolveAuthenticatedCartSkus(Long userId) {
        try {
            CartDto cart = cartService.getCart(userId);
            if (cart == null || cart.getItems() == null) {
                return List.of();
            }
            return cart.getItems().stream()
                    .map(CartItemDto::getProduct)
                    .filter(Objects::nonNull)
                    .filter(p -> Boolean.TRUE.equals(p.getActive()) && p.getSku() != null && !p.getSku().isBlank())
                    .map(p -> p.getSku())
                    .distinct()
                    .collect(Collectors.toList());
        } catch (Exception e) {
            return List.of();
        }
    }

    private String resolveVerifiedScope(UserPrincipal principal, HttpServletRequest request) {
        if (principal != null) {
            return "app_user:" + principal.getId();
        }
        String raw = (request.getRemoteAddr() != null ? request.getRemoteAddr() : "anon")
                + "|"
                + (request.getHeader("User-Agent") != null ? request.getHeader("User-Agent") : "");
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(raw.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder("guest:");
            for (int i = 0; i < 6; i++) {
                sb.append(String.format("%02x", digest[i]));
            }
            return sb.toString();
        } catch (Exception e) {
            return "guest:anon";
        }
    }

    private String buildIdempotencyKey(Long userId, String proposalId, Map<Long, Integer> items) {
        if (proposalId == null || proposalId.isBlank()) {
            return null;
        }
        return userId + ":" + proposalId.trim() + ":" + items.toString();
    }

    private void pruneOldIdempotencyEntries() {
        if (recentProposalConfirmations.size() < 200) {
            return;
        }
        long cutoff = Instant.now().toEpochMilli() - 30000L;
        recentProposalConfirmations.entrySet().removeIf(e -> e.getValue() < cutoff);
    }
}
