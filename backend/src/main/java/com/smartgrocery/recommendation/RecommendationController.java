package com.smartgrocery.recommendation;

import com.fasterxml.jackson.databind.JsonNode;
import com.smartgrocery.ai.AiServiceProxy;
import com.smartgrocery.cart.CartService;
import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderItem;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.order.OrderStatus;
import com.smartgrocery.product.ProductService;
import com.smartgrocery.product.dto.ProductDto;
import com.smartgrocery.security.UserPrincipal;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.time.Duration;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.util.*;

@RestController
@RequestMapping("/api/recommendations")
@RequiredArgsConstructor
public class RecommendationController {

    private static final ZoneId IST_ZONE = ZoneId.of("Asia/Kolkata");
    private static final Set<String> ALLOWED_MODES = Set.of(
            "enhanced_mba", "traditional_mba", "cold_start_contextual", "popularity_fallback"
    );

    private final AiServiceProxy aiServiceProxy;
    private final ProductService productService;
    private final CartService cartService;
    private final OrderRepository orderRepository;
    private final com.smartgrocery.demo.DemoService demoService;

    @GetMapping("/products/{id}")
    @Transactional(readOnly = true)
    public ResponseEntity<ApiResponse<List<Map<String, Object>>>> getProductRecommendations(
            @PathVariable Long id,
            @RequestParam(defaultValue = "4") int limit,
            @RequestParam(defaultValue = "enhanced_mba") String mode,
            @RequestParam(defaultValue = "balanced") String weightProfile,
            @AuthenticationPrincipal UserPrincipal principal
    ) {
        int safeLimit = Math.max(1, Math.min(limit, 12));
        String safeMode = sanitizePublicMode(mode);
        ProductDto current = productService.getProductById(id);
        List<Map<String, Object>> enriched = new ArrayList<>();

        if (current.getSku() != null && current.getSku().startsWith("BIQ-")) {
            List<String> activeSkus = productService.getActiveSkus();
            Map<String, Object> body = buildEnhancedRequestPayload(
                    List.of(current.getSku()),
                    activeSkus,
                    principal,
                    safeMode,
                    weightProfile,
                    safeLimit
            );
            JsonNode enhResp = aiServiceProxy.forwardEnhancedMbaPost("/enhanced-mba/recommend", body);
            enriched.addAll(resolveEnhancedRecommendations(enhResp, Set.of(current.getId()), safeLimit));

            if (enriched.isEmpty()) {
                JsonNode miningResp = aiServiceProxy.forwardMiningRecommendations(
                        List.of(current.getSku()),
                        activeSkus,
                        "basketiq_synthetic",
                        "fp_growth",
                        safeLimit
                );
                enriched.addAll(resolveMiningRecommendations(miningResp, Set.of(current.getId()), safeLimit));
            }
        }

        // Honest same-category fallback without fabricated association metrics if no rule matches or AI is down
        if (enriched.isEmpty() && current.getCategory() != null) {
            try {
                var categoryProducts = productService.searchProducts(
                        current.getCategory().getId(), null, null, null,
                        PageRequest.of(0, safeLimit + 1)
                );
                for (ProductDto p : categoryProducts.getContent()) {
                    if (!p.getId().equals(id) && enriched.size() < safeLimit) {
                        Map<String, Object> map = new HashMap<>();
                        map.put("product", sanitizePublicProduct(p));
                        map.put("support", null);
                        map.put("confidence", null);
                        map.put("lift", null);
                        map.put("leverage", null);
                        map.put("conviction", null);
                        map.put("score", null);
                        map.put("businessValueScore", null);
                        map.put("businessValueScore100", null);
                        map.put("mode", "same_category_fallback");
                        map.put("metricsAvailable", false);
                        map.put("isAssociationRule", false);
                        map.put("isSynthetic", false);
                        map.put("personalizedHistoryUsed", false);
                        map.put("explanationTags", List.of("Same category"));
                        map.put("reason", "Same-category item in " + current.getCategory().getName() + " (no qualifying association rule for this item)");
                        enriched.add(map);
                    }
                }
            } catch (Exception ignored) {}
        }

        return ResponseEntity.ok(ApiResponse.success(enriched));
    }

    @PostMapping("/cart")
    @Transactional(readOnly = true)
    public ResponseEntity<ApiResponse<List<Map<String, Object>>>> getCartRecommendations(
            @RequestBody Map<String, Object> request,
            @AuthenticationPrincipal UserPrincipal principal
    ) {
        int safeLimit = 4;
        Object limitObj = request.get("limit");
        if (limitObj instanceof Number n) {
            safeLimit = Math.max(1, Math.min(n.intValue(), 12));
        }
        String safeMode = sanitizePublicMode(
                request.get("mode") instanceof String m ? m : "enhanced_mba"
        );
        String weightProfile = request.get("weightProfile") instanceof String wp ? wp : "balanced";

        List<Long> cartIds = extractProductIds(request.get("cartProductIds"));
        if (cartIds.isEmpty()) {
            return ResponseEntity.ok(ApiResponse.success(List.of()));
        }

        List<ProductDto> cartProducts = productService.getProductsByIds(cartIds);
        List<String> basketSkus = cartProducts.stream()
                .map(ProductDto::getSku)
                .filter(sku -> sku != null && sku.startsWith("BIQ-"))
                .distinct()
                .toList();

        if (basketSkus.isEmpty()) {
            return ResponseEntity.ok(ApiResponse.success(List.of()));
        }

        List<String> activeSkus = productService.getActiveSkus();
        Map<String, Object> body = buildEnhancedRequestPayload(
                basketSkus, activeSkus, principal, safeMode, weightProfile, safeLimit
        );
        JsonNode enhResp = aiServiceProxy.forwardEnhancedMbaPost("/enhanced-mba/recommend", body);
        List<Map<String, Object>> enriched = resolveEnhancedRecommendations(enhResp, new HashSet<>(cartIds), safeLimit);

        if (enriched.isEmpty()) {
            JsonNode miningResp = aiServiceProxy.forwardMiningRecommendations(
                    basketSkus,
                    activeSkus,
                    "basketiq_synthetic",
                    "fp_growth",
                    safeLimit
            );
            enriched = resolveMiningRecommendations(miningResp, new HashSet<>(cartIds), safeLimit);
        }
        return ResponseEntity.ok(ApiResponse.success(enriched));
    }

    @GetMapping("/personalized")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    @Transactional(readOnly = true)
    public ResponseEntity<ApiResponse<Map<String, Object>>> getPersonalizedRecommendations(
            @RequestParam(defaultValue = "6") int limit,
            @RequestParam(defaultValue = "balanced") String weightProfile,
            @AuthenticationPrincipal UserPrincipal principal
    ) {
        if (principal == null) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED)
                    .body(ApiResponse.error("Authentication required for personalized recommendations"));
        }
        int safeLimit = Math.max(1, Math.min(limit, 12));
        var cartDto = cartService.getCart(principal.getId());
        List<Long> excludedIds = new ArrayList<>();
        List<String> basketSkus = new ArrayList<>();
        if (cartDto != null && cartDto.getItems() != null) {
            for (var item : cartDto.getItems()) {
                if (item.getProduct() != null && item.getProduct().getId() != null) {
                    excludedIds.add(item.getProduct().getId());
                    ProductDto prod = productService.getProductById(item.getProduct().getId());
                    if (prod != null && prod.getSku() != null && prod.getSku().startsWith("BIQ-")) {
                        basketSkus.add(prod.getSku());
                    }
                }
            }
        }
        Map<String, Object> liveHistory = buildLiveCustomerHistory(principal);
        if (basketSkus.isEmpty() && liveHistory != null) {
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> prodHist = (List<Map<String, Object>>) liveHistory.get("productHistory");
            if (prodHist != null) {
                for (Map<String, Object> ph : prodHist) {
                    String sku = (String) ph.get("sku");
                    if (sku != null && !basketSkus.contains(sku) && basketSkus.size() < 3) {
                        basketSkus.add(sku);
                    }
                }
            }
        }
        String mode = basketSkus.isEmpty() ? "popularity_fallback" : "enhanced_mba";
        List<String> activeSkus = productService.getActiveSkus();
        Map<String, Object> body = buildEnhancedRequestPayload(
                basketSkus, activeSkus, principal, mode, weightProfile, safeLimit, liveHistory
        );
        JsonNode enhResp = aiServiceProxy.forwardEnhancedMbaPost("/enhanced-mba/recommend", body);
        List<Map<String, Object>> items = resolveEnhancedRecommendations(enhResp, new HashSet<>(excludedIds), safeLimit);

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("canonicalCustomerId", "app_user:" + principal.getId());
        payload.put("contextKey", resolveCurrentContextKey());
        payload.put("modeUsed", enhResp != null ? enhResp.path("modeUsed").asText(mode) : mode);
        payload.put("historyTier", enhResp != null ? enhResp.path("historyTier").asText("NO_HISTORY") : "NO_HISTORY");
        payload.put("recommendations", items);
        return ResponseEntity.ok(ApiResponse.success(payload));
    }

    private Map<String, Object> buildEnhancedRequestPayload(
            List<String> basketSkus,
            List<String> activeSkus,
            UserPrincipal principal,
            String mode,
            String weightProfile,
            int limit
    ) {
        return buildEnhancedRequestPayload(
                basketSkus, activeSkus, principal, mode, weightProfile, limit, buildLiveCustomerHistory(principal)
        );
    }

    private Map<String, Object> buildEnhancedRequestPayload(
            List<String> basketSkus,
            List<String> activeSkus,
            UserPrincipal principal,
            String mode,
            String weightProfile,
            int limit,
            Map<String, Object> liveHistory
    ) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("datasetId", "basketiq_synthetic");
        body.put("basketItems", basketSkus);
        body.put("activeSkus", activeSkus);
        // SECURITY: Always derive customerId from verified JWT principal, never client payload
        body.put("customerId", principal != null ? "app_user:" + principal.getId() : null);
        body.put("contextKey", resolveCurrentContextKey());
        body.put("mode", mode);
        body.put("weightProfile", weightProfile);
        body.put("limit", limit);
        body.put("includeAdminBreakdown", false);
        if (liveHistory != null) {
            body.put("liveCustomerHistory", liveHistory);
        }
        return body;
    }

    private Map<String, Object> buildLiveCustomerHistory(UserPrincipal principal) {
        if (principal == null) {
            return null;
        }
        return demoService.buildProfileHistory(principal, "MY_ACCOUNT");
    }

    private String sanitizePublicMode(String mode) {
        if (mode == null) {
            return "enhanced_mba";
        }
        String norm = mode.trim().toLowerCase(Locale.ROOT);
        return ALLOWED_MODES.contains(norm) ? norm : "enhanced_mba";
    }

    private String resolveCurrentContextKey() {
        int hour = ZonedDateTime.now(IST_ZONE).getHour();
        if (hour >= 6 && hour <= 11) return "period:MORNING";
        if (hour >= 12 && hour <= 16) return "period:AFTERNOON";
        if (hour >= 17 && hour <= 20) return "period:EVENING";
        return "period:NIGHT";
    }

    private ProductDto sanitizePublicProduct(ProductDto src) {
        if (src == null) return null;
        return ProductDto.builder()
                .id(src.getId())
                .sku(src.getSku())
                .name(src.getName())
                .slug(src.getSlug())
                .description(src.getDescription())
                .category(src.getCategory())
                .subcategory(src.getSubcategory())
                .brand(src.getBrand())
                .price(src.getPrice())
                // Strictly hide internal wholesale cost & provenance from public recommendation responses
                .costPrice(null)
                .costPriceSource(null)
                .unit(src.getUnit())
                .packageQty(src.getPackageQty())
                .packageUnit(src.getPackageUnit())
                .stockQuantity(src.getStockQuantity())
                .imageUrl(src.getImageUrl())
                .active(src.getActive())
                .provenance(src.getProvenance())
                .dietaryTags(src.getDietaryTags())
                .averageRating(src.getAverageRating())
                .reviewCount(src.getReviewCount())
                .createdAt(src.getCreatedAt())
                .updatedAt(src.getUpdatedAt())
                .build();
    }

    private List<Map<String, Object>> resolveEnhancedRecommendations(
            JsonNode enhResp,
            Set<Long> excludedIds,
            int limit
    ) {
        List<Map<String, Object>> enriched = new ArrayList<>();
        if (enhResp == null) {
            return enriched;
        }
        JsonNode recsNode = enhResp.path("recommendations");
        if (!recsNode.isArray()) {
            return enriched;
        }

        Set<Long> seenIds = new HashSet<>(excludedIds);
        for (JsonNode rec : recsNode) {
            if (enriched.size() >= limit) {
                break;
            }
            String sku = rec.path("sku").asText("");
            ProductDto product = productService.getActiveProductBySku(sku);
            if (product == null || seenIds.contains(product.getId())) {
                continue;
            }
            seenIds.add(product.getId());

            List<String> tags = new ArrayList<>();
            if (rec.path("explanationTags").isArray()) {
                for (JsonNode t : rec.path("explanationTags")) {
                    tags.add(t.asText());
                }
            }

            Map<String, Object> map = new LinkedHashMap<>();
            map.put("product", sanitizePublicProduct(product));
            map.put("ruleId", rec.path("ruleId").asText(null));
            map.put("datasetId", rec.path("datasetId").asText(null));
            map.put("isSynthetic", rec.path("isSynthetic").asBoolean(true));
            map.put("mode", rec.path("mode").asText("enhanced_mba"));
            map.put("isAssociationRule", rec.path("isAssociationRule").asBoolean(true));
            map.put("metricsAvailable", rec.path("metricsAvailable").asBoolean(true));
            map.put("support", nullableDouble(rec, "support"));
            map.put("confidence", nullableDouble(rec, "confidence"));
            map.put("lift", nullableDouble(rec, "lift"));
            map.put("combinedSupportCount", rec.path("combinedSupportCount").asInt(0));
            map.put("totalTrainingTransactions", rec.path("totalTrainingTransactions").asInt(0));
            map.put("supportingRuleCount", rec.path("supportingRuleCount").asInt(1));
            map.put("traditionalRank", rec.hasNonNull("traditionalRank") ? rec.path("traditionalRank").asInt() : null);
            map.put("enhancedRank", rec.hasNonNull("enhancedRank") ? rec.path("enhancedRank").asInt() : null);
            map.put("businessValueScore", nullableDouble(rec, "businessValueScore"));
            map.put("businessValueScore100", nullableDouble(rec, "businessValueScore100"));
            map.put("score", nullableDouble(rec, "score"));
            map.put("weightProfile", rec.path("weightProfile").asText(null));
            map.put("evidenceCoverage", nullableDouble(rec, "evidenceCoverage"));
            map.put("personalizedHistoryUsed", rec.path("personalizedHistoryUsed").asBoolean(false));
            map.put("historyTier", rec.path("historyTier").asText(null));
            map.put("explanationTags", tags);
            map.put("reason", rec.path("reason").asText("Association rule match"));
            enriched.add(map);
        }
        return enriched;
    }

    private List<Map<String, Object>> resolveMiningRecommendations(
            JsonNode miningResp,
            Set<Long> excludedIds,
            int limit
    ) {
        List<Map<String, Object>> enriched = new ArrayList<>();
        if (miningResp == null || miningResp.path("unavailable").asBoolean(false)) {
            return enriched;
        }
        JsonNode recsNode = miningResp.path("recommendations");
        if (!recsNode.isArray()) {
            return enriched;
        }

        Set<Long> seenIds = new HashSet<>(excludedIds);
        for (JsonNode rec : recsNode) {
            if (enriched.size() >= limit) {
                break;
            }
            String sku = rec.path("sku").asText("");
            ProductDto product = productService.getActiveProductBySku(sku);
            if (product == null || seenIds.contains(product.getId())) {
                continue;
            }
            seenIds.add(product.getId());

            Map<String, Object> map = new HashMap<>();
            map.put("product", sanitizePublicProduct(product));
            map.put("ruleId", rec.path("ruleId").asText(null));
            map.put("algorithm", rec.path("algorithm").asText(null));
            map.put("datasetId", rec.path("datasetId").asText(null));
            map.put("isSynthetic", rec.path("isSynthetic").asBoolean(true));
            map.put("mode", "traditional_mba");
            map.put("support", nullableDouble(rec, "support"));
            map.put("confidence", nullableDouble(rec, "confidence"));
            map.put("lift", nullableDouble(rec, "lift"));
            map.put("leverage", nullableDouble(rec, "leverage"));
            map.put("conviction", nullableDouble(rec, "conviction"));
            map.put("convictionIsInfinite", rec.path("convictionIsInfinite").asBoolean(false));
            map.put("combinedSupportCount", rec.path("combinedSupportCount").asInt(0));
            map.put("totalTrainingTransactions", rec.path("totalTrainingTransactions").asInt(0));
            map.put("supportingRuleCount", rec.path("supportingRuleCount").asInt(1));
            map.put("score", nullableDouble(rec, "score"));
            map.put("metricsAvailable", rec.path("metricsAvailable").asBoolean(true));
            map.put("isAssociationRule", rec.path("isAssociationRule").asBoolean(true));
            map.put("personalizedHistoryUsed", false);
            map.put("explanationTags", List.of("FP-Growth rule"));
            map.put("reason", rec.path("reason").asText("Association rule match"));
            enriched.add(map);
        }
        return enriched;
    }

    private List<Long> extractProductIds(Object raw) {
        if (!(raw instanceof List<?> list)) {
            return List.of();
        }
        List<Long> ids = new ArrayList<>();
        for (Object item : list) {
            if (item instanceof Number n) {
                ids.add(n.longValue());
            } else if (item instanceof String s) {
                try {
                    ids.add(Long.parseLong(s.trim()));
                } catch (NumberFormatException ignored) {}
            }
        }
        return ids;
    }

    private Double nullableDouble(JsonNode node, String field) {
        JsonNode val = node.get(field);
        if (val == null || val.isNull() || !val.isNumber()) {
            return null;
        }
        return val.asDouble();
    }
}
