package com.smartgrocery.demo;

import com.fasterxml.jackson.databind.JsonNode;
import com.smartgrocery.ai.AiServiceProxy;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderItem;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.order.OrderStatus;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.product.ProductService;
import com.smartgrocery.product.dto.ProductDto;
import com.smartgrocery.security.UserPrincipal;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.Duration;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.ZonedDateTime;
import java.util.*;

@Service
@RequiredArgsConstructor
public class DemoService {

    private static final ZoneId IST_ZONE = ZoneId.of("Asia/Kolkata");
    public static final Set<String> VALID_PROFILES = Set.of(
            "MY_ACCOUNT", "DEMO_NEW", "DEMO_LIMITED", "DEMO_ESTABLISHED"
    );

    private final DemoTransactionRepository demoTransactionRepository;
    private final OrderRepository orderRepository;
    private final ProductRepository productRepository;
    private final ProductService productService;
    private final UserRepository userRepository;
    private final AiServiceProxy aiServiceProxy;

    @Transactional(readOnly = true)
    public List<Map<String, Object>> getDeterministicProfiles(UserPrincipal principal) {
        List<Map<String, Object>> out = new ArrayList<>();
        if (principal != null) {
            Map<String, Object> hist = buildProfileHistory(principal, "MY_ACCOUNT");
            int cnt = hist != null ? ((Number) hist.get("eligibleOrdersCount")).intValue() : 0;
            String tier = cnt == 0 ? "NO_HISTORY" : cnt < 5 ? "LIMITED_HISTORY" : "ESTABLISHED_HISTORY";
            out.add(Map.of(
                    "profileKey", "MY_ACCOUNT",
                    "label", "My Authenticated Account (" + tier + ", " + cnt + " orders)",
                    "historyTier", tier,
                    "eligibleOrdersCount", cnt,
                    "description", "Live account history combining real completed orders and your simulated demo purchases."
            ));
        }

        out.add(buildProfileSummary(principal, "DEMO_NEW", "New Customer (Cold-Start)",
                "Zero prior orders; demonstrates missing-component weight renormalization and contextual/association ranking."));
        out.add(buildProfileSummary(principal, "DEMO_LIMITED", "Limited-History Customer",
                "2 prior orders in Staples & Dairy; demonstrates Bayesian shrinkage personalization."));
        out.add(buildProfileSummary(principal, "DEMO_ESTABLISHED", "Returning Customer (Established)",
                "6 prior orders across Staples, Beverages & Home Care; demonstrates established affinity & personal novelty."));
        return out;
    }

    private Map<String, Object> buildProfileSummary(
            UserPrincipal principal, String key, String label, String description) {
        Map<String, Object> hist = buildProfileHistory(principal, key);
        int cnt = hist != null ? ((Number) hist.get("eligibleOrdersCount")).intValue() : 0;
        String tier = cnt == 0 ? "NO_HISTORY" : cnt < 5 ? "LIMITED_HISTORY" : "ESTABLISHED_HISTORY";
        return Map.of(
                "profileKey", key,
                "label", label + " (" + cnt + " orders)",
                "historyTier", tier,
                "eligibleOrdersCount", cnt,
                "description", description
        );
    }

    @Transactional
    public Map<String, Object> simulatePurchase(
            UserPrincipal principal,
            List<Map<String, Object>> itemsReq,
            String idempotencyKey,
            String demoProfileKey
    ) {
        if (principal == null) {
            throw new IllegalStateException("Authentication required to simulate a demo purchase");
        }
        if (itemsReq == null || itemsReq.isEmpty()) {
            throw new IllegalArgumentException("At least one basket item is required");
        }
        String cleanProfile = (demoProfileKey != null && VALID_PROFILES.contains(demoProfileKey))
                ? demoProfileKey : "MY_ACCOUNT";
        String cleanIdemp = (idempotencyKey != null && !idempotencyKey.isBlank())
                ? idempotencyKey.trim()
                : "demo-" + UUID.randomUUID();

        Optional<DemoTransaction> existing = demoTransactionRepository.findByUserIdAndIdempotencyKey(principal.getId(), cleanIdemp);
        if (existing.isPresent()) {
            return formatDemoReceipt(existing.get(), principal, cleanProfile, true);
        }

        User user = userRepository.findById(principal.getId())
                .orElseThrow(() -> new IllegalStateException("User account not found"));

        DemoTransaction tx = DemoTransaction.builder()
                .demoNumber("DEMO-TX-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase(Locale.ROOT))
                .user(user)
                .demoProfileKey(cleanProfile)
                .idempotencyKey(cleanIdemp)
                .totalAmount(BigDecimal.ZERO)
                .status("DEMO_SIMULATED")
                .build();

        BigDecimal total = BigDecimal.ZERO;
        List<DemoTransactionItem> txItems = new ArrayList<>();
        for (Map<String, Object> req : itemsReq) {
            Long pid = req.get("productId") != null ? Long.valueOf(String.valueOf(req.get("productId"))) : null;
            int qty = req.get("quantity") != null ? Math.max(1, Integer.parseInt(String.valueOf(req.get("quantity")))) : 1;
            if (pid == null) continue;
            Product product = productRepository.findById(pid)
                    .orElseThrow(() -> new IllegalArgumentException("Product not found: " + pid));
            BigDecimal price = product.getPrice() != null ? product.getPrice() : BigDecimal.ZERO;
            total = total.add(price.multiply(BigDecimal.valueOf(qty)));
            txItems.add(DemoTransactionItem.builder()
                    .demoTransaction(tx)
                    .product(product)
                    .productNameSnapshot(product.getName())
                    .unitPriceSnapshot(price)
                    .quantity(qty)
                    .build());
        }
        if (txItems.isEmpty()) {
            throw new IllegalArgumentException("No valid products in simulated basket");
        }

        tx.setTotalAmount(total);
        tx.setItems(txItems);
        DemoTransaction saved = demoTransactionRepository.save(tx);
        return formatDemoReceipt(saved, principal, cleanProfile, false);
    }

    @Transactional(readOnly = true)
    public List<Map<String, Object>> getUserDemoHistory(UserPrincipal principal) {
        if (principal == null) return List.of();
        return demoTransactionRepository.findByUserIdOrderByCreatedAtDesc(principal.getId()).stream()
                .map(tx -> Map.<String, Object>of(
                        "demoNumber", tx.getDemoNumber(),
                        "demoProfileKey", tx.getDemoProfileKey() != null ? tx.getDemoProfileKey() : "MY_ACCOUNT",
                        "status", tx.getStatus(),
                        "totalAmount", tx.getTotalAmount(),
                        "itemCount", tx.getItems().size(),
                        "createdAt", String.valueOf(tx.getCreatedAt())
                ))
                .toList();
    }

    @Transactional(readOnly = true)
    public Map<String, Object> getBasketRecommendations(
            UserPrincipal principal,
            List<Long> cartProductIds,
            String demoProfileKey,
            boolean analystMode,
            int limit
    ) {
        int safeLimit = Math.max(1, Math.min(limit, 8));
        String profileKey = (demoProfileKey != null && VALID_PROFILES.contains(demoProfileKey))
                ? demoProfileKey
                : (principal != null ? "MY_ACCOUNT" : "DEMO_NEW");

        List<String> basketSkus = new ArrayList<>();
        Set<Long> excludeIds = new HashSet<>();
        if (cartProductIds != null) {
            for (Long pid : cartProductIds) {
                if (pid == null) continue;
                excludeIds.add(pid);
                try {
                    ProductDto dto = productService.getProductById(pid);
                    if (dto.getSku() != null && dto.getSku().startsWith("BIQ-")) {
                        basketSkus.add(dto.getSku());
                    }
                } catch (Exception ignored) {
                }
            }
        }

        Map<String, Object> hist = buildProfileHistory(principal, profileKey);
        int orderCnt = hist != null ? ((Number) hist.get("eligibleOrdersCount")).intValue() : 0;
        String historyTier = orderCnt == 0 ? "NO_HISTORY" : orderCnt < 5 ? "LIMITED_HISTORY" : "ESTABLISHED_HISTORY";

        if (basketSkus.isEmpty()) {
            return Map.of(
                    "profileKey", profileKey,
                    "historyTier", historyTier,
                    "eligibleOrdersCount", orderCnt,
                    "customerHistory", hist != null ? hist : Map.of(),
                    "traditionalRecommendations", List.of(),
                    "enhancedRecommendations", List.of(),
                    "frequentlyBoughtTogether", List.of(),
                    "personalizedSuggestions", List.of(),
                    "novelDiscovery", List.of(),
                    "message", "Add BasketIQ products to the basket to compute live MBA & BVS recommendations."
            );
        }

        List<String> activeSkus = productService.getActiveSkus();
        String ctxKey = resolveCurrentContextKey();
        String custId = "MY_ACCOUNT".equals(profileKey) && principal != null
                ? "app_user:" + principal.getId()
                : "demo_profile:" + profileKey;

        Map<String, Object> enhReq = new LinkedHashMap<>();
        enhReq.put("datasetId", "basketiq_synthetic");
        enhReq.put("basketItems", basketSkus);
        enhReq.put("activeSkus", activeSkus);
        enhReq.put("customerId", custId);
        enhReq.put("contextKey", ctxKey);
        enhReq.put("mode", "enhanced_mba");
        enhReq.put("weightProfile", "balanced");
        enhReq.put("limit", safeLimit);
        enhReq.put("includeAdminBreakdown", analystMode);
        if (hist != null) enhReq.put("liveCustomerHistory", hist);

        Map<String, Object> tradReq = new LinkedHashMap<>(enhReq);
        tradReq.put("mode", "traditional_mba");

        JsonNode enhResp = aiServiceProxy.forwardEnhancedMbaPost("/enhanced-mba/recommend", enhReq);
        JsonNode tradResp = aiServiceProxy.forwardEnhancedMbaPost("/enhanced-mba/recommend", tradReq);

        List<Map<String, Object>> enhList = resolveRecItems(enhResp, excludeIds, analystMode);
        List<Map<String, Object>> tradList = resolveRecItems(tradResp, excludeIds, false);

        List<Map<String, Object>> fbt = enhList.stream()
                .sorted((a, b) -> Double.compare(
                        asDouble(b.get("confidence")),
                        asDouble(a.get("confidence"))
                ))
                .limit(3)
                .toList();

        List<Map<String, Object>> personalized = orderCnt > 0
                ? enhList.stream()
                        .sorted((a, b) -> Double.compare(
                                asDouble(b.get("customerRelevanceScore")),
                                asDouble(a.get("customerRelevanceScore"))
                        ))
                        .limit(3)
                        .toList()
                : List.of();

        List<Map<String, Object>> novel = enhList.stream()
                .sorted((a, b) -> Double.compare(
                        asDouble(b.get("noveltyScore")),
                        asDouble(a.get("noveltyScore"))
                ))
                .limit(3)
                .toList();

        Map<String, Object> result = new LinkedHashMap<>();
        result.put("profileKey", profileKey);
        result.put("contextKey", ctxKey);
        result.put("historyTier", historyTier);
        result.put("eligibleOrdersCount", orderCnt);
        result.put("customerHistory", hist != null ? hist : Map.of());
        result.put("traditionalRecommendations", tradList);
        result.put("enhancedRecommendations", enhList);
        result.put("frequentlyBoughtTogether", fbt);
        result.put("personalizedSuggestions", personalized);
        result.put("novelDiscovery", novel);
        result.put("message", enhList.isEmpty() ? "No association rules matched this basket combination." : null);
        return result;
    }

    public Map<String, Object> buildProfileHistory(UserPrincipal principal, String profileKey) {
        Map<String, Integer> skuOrders = new LinkedHashMap<>();
        Map<String, String> skuCats = new HashMap<>();
        int totalOrders = 0;
        double totalSpend = 0.0;

        if ("DEMO_LIMITED".equals(profileKey)) {
            totalOrders = 2;
            totalSpend = 840.0;
            addDeterministicSku(skuOrders, skuCats, "BIQ-001", "staples-essentials", 2);
            addDeterministicSku(skuOrders, skuCats, "BIQ-018", "staples-essentials", 1);
            addDeterministicSku(skuOrders, skuCats, "BIQ-049", "dairy-breakfast", 2);
            addDeterministicSku(skuOrders, skuCats, "BIQ-063", "dairy-breakfast", 1);
        } else if ("DEMO_ESTABLISHED".equals(profileKey)) {
            totalOrders = 6;
            totalSpend = 3420.0;
            addDeterministicSku(skuOrders, skuCats, "BIQ-001", "staples-essentials", 4);
            addDeterministicSku(skuOrders, skuCats, "BIQ-018", "staples-essentials", 3);
            addDeterministicSku(skuOrders, skuCats, "BIQ-031", "cooking-oils-spices", 3);
            addDeterministicSku(skuOrders, skuCats, "BIQ-049", "dairy-breakfast", 5);
            addDeterministicSku(skuOrders, skuCats, "BIQ-063", "dairy-breakfast", 4);
            addDeterministicSku(skuOrders, skuCats, "BIQ-082", "beverages", 3);
            addDeterministicSku(skuOrders, skuCats, "BIQ-129", "household-essentials", 2);
        } else if ("MY_ACCOUNT".equals(profileKey) && principal != null) {
            List<Order> realOrders = orderRepository
                    .findByUserIdOrderByCreatedAtDesc(principal.getId(), PageRequest.of(0, 200))
                    .getContent();
            for (Order ord : realOrders) {
                if (ord.getOrderStatus() != OrderStatus.CONFIRMED
                        && ord.getOrderStatus() != OrderStatus.SHIPPED
                        && ord.getOrderStatus() != OrderStatus.DELIVERED) {
                    continue;
                }
                totalOrders++;
                if (ord.getTotalAmount() != null) totalSpend += ord.getTotalAmount().doubleValue();
                Set<String> seen = new HashSet<>();
                if (ord.getItems() != null) {
                    for (OrderItem it : ord.getItems()) {
                        if (it.getProduct() == null || it.getProduct().getSku() == null) continue;
                        String sku = it.getProduct().getSku();
                        if (sku.startsWith("BIQ-") && seen.add(sku)) {
                            skuOrders.merge(sku, 1, Integer::sum);
                            if (it.getProduct().getCategory() != null) {
                                skuCats.putIfAbsent(sku, it.getProduct().getCategory().getSlug());
                            }
                        }
                    }
                }
            }
        }

        // Merge any isolated DemoTransactions recorded by this authenticated user for this profileKey
        if (principal != null) {
            List<DemoTransaction> demos = demoTransactionRepository.findByUserIdOrderByCreatedAtDesc(principal.getId());
            for (DemoTransaction dtx : demos) {
                String dKey = dtx.getDemoProfileKey() != null ? dtx.getDemoProfileKey() : "MY_ACCOUNT";
                if (!profileKey.equals(dKey)) continue;
                totalOrders++;
                if (dtx.getTotalAmount() != null) totalSpend += dtx.getTotalAmount().doubleValue();
                Set<String> seen = new HashSet<>();
                if (dtx.getItems() != null) {
                    for (DemoTransactionItem it : dtx.getItems()) {
                        if (it.getProduct() == null || it.getProduct().getSku() == null) continue;
                        String sku = it.getProduct().getSku();
                        if (sku.startsWith("BIQ-") && seen.add(sku)) {
                            skuOrders.merge(sku, 1, Integer::sum);
                            if (it.getProduct().getCategory() != null) {
                                skuCats.putIfAbsent(sku, it.getProduct().getCategory().getSlug());
                            }
                        }
                    }
                }
            }
        }

        if (totalOrders == 0) {
            return null;
        }

        Map<String, Integer> catCounts = new LinkedHashMap<>();
        List<Map<String, Object>> prodHistory = new ArrayList<>();
        for (Map.Entry<String, Integer> e : skuOrders.entrySet()) {
            String sku = e.getKey();
            String cat = skuCats.get(sku);
            if (cat != null) catCounts.merge(cat, e.getValue(), Integer::sum);
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("sku", sku);
            row.put("canonicalProductId", "basketiq:" + sku);
            row.put("categorySlug", cat);
            row.put("orderCount", e.getValue());
            row.put("daysSinceLastPurchase", 2.0);
            prodHistory.add(row);
        }

        List<Map<String, Object>> catHistory = new ArrayList<>();
        for (Map.Entry<String, Integer> e : catCounts.entrySet()) {
            catHistory.add(Map.of("categorySlug", e.getKey(), "orderCount", e.getValue()));
        }

        Map<String, Object> hist = new LinkedHashMap<>();
        hist.put("canonicalCustomerId", "MY_ACCOUNT".equals(profileKey) && principal != null
                ? "app_user:" + principal.getId()
                : "demo_profile:" + profileKey);
        hist.put("eligibleOrdersCount", totalOrders);
        hist.put("totalSpend", Math.round(totalSpend * 100.0) / 100.0);
        hist.put("daysSinceLastOrder", 1.0);
        hist.put("productHistory", prodHistory);
        hist.put("categoryHistory", catHistory);
        return hist;
    }

    private void addDeterministicSku(
            Map<String, Integer> skuOrders, Map<String, String> skuCats, String sku, String cat, int count) {
        skuOrders.put(sku, count);
        skuCats.put(sku, cat);
    }

    private Map<String, Object> formatDemoReceipt(
            DemoTransaction tx, UserPrincipal principal, String profileKey, boolean idempotentReplay) {
        Map<String, Object> updatedHist = buildProfileHistory(principal, profileKey);
        int cnt = updatedHist != null ? ((Number) updatedHist.get("eligibleOrdersCount")).intValue() : 0;
        String tier = cnt == 0 ? "NO_HISTORY" : cnt < 5 ? "LIMITED_HISTORY" : "ESTABLISHED_HISTORY";
        return Map.of(
                "demoNumber", tx.getDemoNumber(),
                "status", tx.getStatus(),
                "demoProfileKey", profileKey,
                "totalAmount", tx.getTotalAmount(),
                "itemCount", tx.getItems() != null ? tx.getItems().size() : 0,
                "idempotentReplay", idempotentReplay,
                "updatedHistoryTier", tier,
                "updatedEligibleOrdersCount", cnt,
                "isolationNotice", "Recorded in isolated demo_transactions table; production orders, payments, and product stock were not modified."
        );
    }

    private List<Map<String, Object>> resolveRecItems(JsonNode resp, Set<Long> excludeIds, boolean analystMode) {
        List<Map<String, Object>> out = new ArrayList<>();
        if (resp == null || !resp.has("recommendations") || !resp.get("recommendations").isArray()) {
            return out;
        }
        for (JsonNode node : resp.get("recommendations")) {
            String sku = node.path("sku").asText("");
            if (sku.isBlank()) continue;
            try {
                Product prod = productRepository.findBySku(sku).orElse(null);
                if (prod == null || excludeIds.contains(prod.getId())) continue;
                Map<String, Object> item = new LinkedHashMap<>();
                item.put("product", Map.of(
                        "id", prod.getId(),
                        "sku", prod.getSku(),
                        "name", prod.getName(),
                        "price", prod.getPrice(),
                        "imageUrl", prod.getImageUrl() != null ? prod.getImageUrl() : "",
                        "categoryName", prod.getCategory() != null ? prod.getCategory().getName() : ""
                ));
                item.put("support", node.path("support").isNumber() ? node.get("support").asDouble() : null);
                item.put("confidence", node.path("confidence").isNumber() ? node.get("confidence").asDouble() : null);
                item.put("lift", node.path("lift").isNumber() ? node.get("lift").asDouble() : null);
                item.put("businessValueScore", node.path("businessValueScore").isNumber() ? node.get("businessValueScore").asDouble() : null);
                item.put("businessValueScore100", node.path("businessValueScore100").isNumber() ? node.get("businessValueScore100").asDouble() : null);
                item.put("traditionalRank", node.path("traditionalRank").isInt() ? node.get("traditionalRank").asInt() : null);
                item.put("enhancedRank", node.path("enhancedRank").isInt() ? node.get("enhancedRank").asInt() : null);
                item.put("explanation", node.path("explanation").asText("Frequently co-purchased in observed baskets."));
                item.put("ruleId", node.path("ruleId").asText(""));
                JsonNode bd = node.path("adminBreakdown");
                item.put("customerRelevanceScore", bd.path("componentScores").path("customer_relevance").isNumber()
                        ? bd.path("componentScores").path("customer_relevance").asDouble() : 0.0);
                item.put("noveltyScore", bd.path("componentScores").path("novelty").isNumber()
                        ? bd.path("componentScores").path("novelty").asDouble() : 0.0);
                if (analystMode && !bd.isMissingNode()) {
                    item.put("analystBreakdown", bd);
                }
                out.add(item);
            } catch (Exception ignored) {
            }
        }
        return out;
    }

    private double asDouble(Object o) {
        return o instanceof Number ? ((Number) o).doubleValue() : 0.0;
    }

    private String resolveCurrentContextKey() {
        int hour = ZonedDateTime.now(IST_ZONE).getHour();
        if (hour >= 6 && hour <= 11) return "period:MORNING";
        if (hour >= 12 && hour <= 16) return "period:AFTERNOON";
        if (hour >= 17 && hour <= 20) return "period:EVENING";
        return "period:NIGHT";
    }
}
