package com.smartgrocery.admin;

import com.fasterxml.jackson.databind.JsonNode;
import com.smartgrocery.admin.dto.AdminProductRequest;
import com.smartgrocery.admin.dto.AdminProductUpdateRequest;
import com.smartgrocery.ai.AiServiceProxy;
import com.smartgrocery.category.Category;
import com.smartgrocery.category.CategoryRepository;
import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.common.ResourceNotFoundException;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.dto.OrderDto;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.order.OrderService;
import com.smartgrocery.order.OrderStatus;
import com.smartgrocery.product.CatalogueSeederService;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.product.ProductService;
import com.smartgrocery.product.dto.ProductDto;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/admin")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class AdminController {

    private final ProductRepository productRepository;
    private final ProductService productService;
    private final CatalogueSeederService catalogueSeederService;
    private final CategoryRepository categoryRepository;
    private final OrderRepository orderRepository;
    private final OrderService orderService;
    private final AiServiceProxy aiServiceProxy;

    // --- Association-Rule Mining Inspection (Phase 4) ---
    @GetMapping("/mining/metadata")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getMiningMetadata(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId,
            @RequestParam(defaultValue = "fp_growth") String algorithm
    ) {
        JsonNode meta = aiServiceProxy.getMiningMetadata(datasetId, algorithm);
        if (meta == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "datasetId", datasetId, "algorithm", algorithm),
                    "AI mining inspection service currently unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "metadata", meta)));
    }

    @GetMapping("/mining/rules")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getMiningRules(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId,
            @RequestParam(defaultValue = "fp_growth") String algorithm,
            @RequestParam(defaultValue = "confidence") String sortBy,
            @RequestParam(required = false) String search,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "15") int pageSize
    ) {
        int clampedSize = Math.max(1, Math.min(pageSize, 50));
        int clampedPage = Math.max(1, page);
        JsonNode result = aiServiceProxy.getMiningRules(datasetId, algorithm, sortBy, search, clampedPage, clampedSize);
        if (result == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "items", List.of(), "total", 0),
                    "AI mining rules currently unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "data", result)));
    }

    // --- Customer & Temporal Intelligence Inspection (Phase 5) ---
    @GetMapping("/intelligence/overview")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getIntelligenceOverview(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId
    ) {
        JsonNode meta = aiServiceProxy.getIntelligenceArtifact("/intelligence/metadata", Map.of("dataset_id", datasetId));
        JsonNode segments = aiServiceProxy.getIntelligenceArtifact("/intelligence/segments", Map.of("dataset_id", datasetId));
        JsonNode clusters = aiServiceProxy.getIntelligenceArtifact("/intelligence/clusters", Map.of("dataset_id", datasetId));

        if (meta == null || segments == null || clusters == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "datasetId", datasetId),
                    "Customer intelligence service currently unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of(
                "available", true,
                "datasetId", datasetId,
                "metadata", meta,
                "segments", segments,
                "clusters", clusters
        )));
    }

    @GetMapping("/intelligence/temporal")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getIntelligenceTemporal(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId,
            @RequestParam(defaultValue = "period") String contextType,
            @RequestParam(required = false) String contextValue,
            @RequestParam(defaultValue = "12") int limit
    ) {
        int clampedLimit = Math.max(1, Math.min(limit, 50));
        JsonNode summary = aiServiceProxy.getIntelligenceArtifact("/intelligence/temporal-summary", Map.of("dataset_id", datasetId));
        Map<String, Object> prodParams = new HashMap<>();
        prodParams.put("dataset_id", datasetId);
        prodParams.put("context_type", contextType);
        if (contextValue != null && !contextValue.isBlank()) {
            prodParams.put("context_value", contextValue.trim());
        }
        prodParams.put("limit", clampedLimit);
        JsonNode products = aiServiceProxy.getIntelligenceArtifact("/intelligence/temporal-products", prodParams);

        if (summary == null || products == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "datasetId", datasetId),
                    "Temporal intelligence currently unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of(
                "available", true,
                "datasetId", datasetId,
                "summary", summary,
                "products", products
        )));
    }

    @GetMapping("/intelligence/customer-profile")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getAdminDemoCustomerProfile(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId,
            @RequestParam String customerId
    ) {
        String encodedCid = org.springframework.web.util.UriUtils.encodePathSegment(customerId, java.nio.charset.StandardCharsets.UTF_8);
        JsonNode profile = aiServiceProxy.getIntelligenceArtifact("/intelligence/customer-profile/" + encodedCid, Map.of("dataset_id", datasetId));
        if (profile == null) {
            return ResponseEntity.ok(ApiResponse.success(Map.of("available", false, "customerId", customerId)));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "data", profile)));
    }

    // --- Analytics ---
    @GetMapping("/analytics")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getAnalytics() {
        long activeProducts = productRepository.countByActiveTrue();
        long storefrontProducts = productRepository.countByActiveTrueAndStorefrontVisibleTrue();
        long totalProducts = productRepository.count();
        List<Order> allOrders = orderRepository.findAll();
        long totalOrders = allOrders.size();

        BigDecimal totalRevenue = allOrders.stream()
                .filter(o -> o.getOrderStatus() != OrderStatus.CANCELLED && o.getOrderStatus() != OrderStatus.PAYMENT_FAILED)
                .map(Order::getTotalAmount)
                .reduce(BigDecimal.ZERO, BigDecimal::add);

        long pendingOrders = allOrders.stream().filter(o -> o.getOrderStatus() == OrderStatus.PENDING_PAYMENT).count();
        long confirmedOrders = allOrders.stream().filter(o -> o.getOrderStatus() == OrderStatus.CONFIRMED).count();

        Map<String, Object> stats = new HashMap<>();
        stats.put("totalProducts", activeProducts);
        stats.put("storefrontProducts", storefrontProducts);
        stats.put("totalCatalogRecords", totalProducts);
        stats.put("totalOrders", totalOrders);
        stats.put("totalRevenue", totalRevenue);
        stats.put("pendingOrders", pendingOrders);
        stats.put("confirmedOrders", confirmedOrders);

        return ResponseEntity.ok(ApiResponse.success(stats));
    }

    @PostMapping("/catalogue/seed")
    public ResponseEntity<ApiResponse<CatalogueSeederService.SeedReport>> seedCatalogue(
            @RequestParam(defaultValue = "false") boolean dryRun
    ) {
        CatalogueSeederService.SeedReport report = catalogueSeederService.seedDefaultCatalogue(dryRun);
        return ResponseEntity.ok(ApiResponse.success(report, dryRun ? "Catalogue dry-run completed" : "Catalogue seeded"));
    }

    // --- Product Management ---
    @PostMapping("/products")
    public ResponseEntity<ApiResponse<ProductDto>> createProduct(@Valid @RequestBody AdminProductRequest body) {
        Category category = categoryRepository.findById(body.getCategoryId())
                .orElseThrow(() -> new ResourceNotFoundException("Category not found: " + body.getCategoryId()));

        Product product = Product.builder()
                .sku(body.getSku() != null && !body.getSku().isBlank() ? body.getSku().trim() : null)
                .name(body.getName().trim())
                .description(body.getDescription() != null ? body.getDescription().trim() : null)
                .category(category)
                .subcategory(body.getSubcategory() != null ? body.getSubcategory().trim() : null)
                .brand(body.getBrand() != null ? body.getBrand().trim() : null)
                .price(body.getPrice())
                .costPrice(body.getCostPrice())
                .costPriceSource(body.getCostPrice() != null ? "ACTUAL" : "UNAVAILABLE")
                .unit(body.getUnit().trim())
                .stockQuantity(body.getStockQuantity())
                .imageUrl(body.getImageUrl() != null ? body.getImageUrl().trim() : null)
                .provenance("ADMIN_CREATED")
                .active(true)
                .build();

        Product saved = productRepository.save(product);
        return ResponseEntity.ok(ApiResponse.success(productService.mapToDto(saved), "Product created successfully"));
    }

    @PutMapping("/products/{id}")
    public ResponseEntity<ApiResponse<ProductDto>> updateProduct(
            @PathVariable Long id,
            @Valid @RequestBody AdminProductUpdateRequest body) {
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Product not found: " + id));

        if (body.getName() != null) product.setName(body.getName().trim());
        if (body.getDescription() != null) product.setDescription(body.getDescription().trim());
        if (body.getBrand() != null) product.setBrand(body.getBrand().trim());
        if (body.getPrice() != null) product.setPrice(body.getPrice());
        if (body.getCostPrice() != null) {
            product.setCostPrice(body.getCostPrice());
            product.setCostPriceSource("ACTUAL");
        }
        if (body.getUnit() != null) product.setUnit(body.getUnit().trim());
        if (body.getStockQuantity() != null) product.setStockQuantity(body.getStockQuantity());
        if (body.getImageUrl() != null) product.setImageUrl(body.getImageUrl().trim());
        if (body.getActive() != null) product.setActive(body.getActive());

        if (body.getCategoryId() != null) {
            Category category = categoryRepository.findById(body.getCategoryId())
                    .orElseThrow(() -> new ResourceNotFoundException("Category not found: " + body.getCategoryId()));
            product.setCategory(category);
        }

        Product saved = productRepository.save(product);
        return ResponseEntity.ok(ApiResponse.success(productService.mapToDto(saved), "Product updated successfully"));
    }

    @PatchMapping("/products/{id}/stock")
    public ResponseEntity<ApiResponse<ProductDto>> updateStock(@PathVariable Long id, @RequestParam Integer stock) {
        if (stock == null || stock < 0) {
            throw new BadRequestException("Stock quantity cannot be negative.");
        }
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Product not found: " + id));
        product.setStockQuantity(stock);
        Product saved = productRepository.save(product);
        return ResponseEntity.ok(ApiResponse.success(productService.mapToDto(saved), "Stock updated"));
    }

    @DeleteMapping("/products/{id}")
    public ResponseEntity<ApiResponse<Void>> deactivateProduct(@PathVariable Long id) {
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Product not found: " + id));
        product.setActive(false);
        productRepository.save(product);
        return ResponseEntity.ok(ApiResponse.success(null, "Product deactivated successfully"));
    }

    // --- Order Management ---
    @GetMapping("/orders")
    @Transactional(readOnly = true)
    public ResponseEntity<ApiResponse<Page<com.smartgrocery.order.dto.OrderDto>>> getAllOrders(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        Pageable pageable = PageRequest.of(page, size, Sort.by("createdAt").descending());
        Page<com.smartgrocery.order.dto.OrderDto> orders = orderRepository.findAll(pageable).map(orderService::mapToDto);
        return ResponseEntity.ok(ApiResponse.success(orders));
    }

    @PatchMapping("/orders/{id}/status")
    @Transactional
    public ResponseEntity<ApiResponse<com.smartgrocery.order.dto.OrderDto>> updateOrderStatus(
            @PathVariable Long id,
            @RequestParam OrderStatus status
    ) {
        Order order = orderRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Order not found: " + id));

        if (!order.getOrderStatus().canTransitionTo(status)) {
            throw new BadRequestException("Cannot transition from " + order.getOrderStatus() + " to " + status);
        }

        order.setOrderStatus(status);
        Order saved = orderRepository.save(order);
        return ResponseEntity.ok(ApiResponse.success(orderService.mapToDto(saved), "Order status updated"));
    }

    // --- Enhanced MBA & BVS Inspection (Phase 6, Admin-Only) ---

    @GetMapping("/enhanced-mba/configurations")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getEnhancedMbaConfigurations() {
        JsonNode configs = aiServiceProxy.getEnhancedMbaGet("/enhanced-mba/configurations", null);
        if (configs == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "reason", "Enhanced MBA service currently unavailable"),
                    "Enhanced MBA configurations unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "configurations", configs)));
    }

    @GetMapping("/enhanced-mba/metadata")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getEnhancedMbaMetadata(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId
    ) {
        JsonNode meta = aiServiceProxy.getEnhancedMbaGet("/enhanced-mba/metadata", Map.of("datasetId", datasetId));
        if (meta == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "datasetId", datasetId),
                    "Enhanced MBA metadata unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "data", meta)));
    }

    @GetMapping("/enhanced-mba/validation-summary")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getEnhancedMbaValidationSummary(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId
    ) {
        JsonNode summary = aiServiceProxy.getEnhancedMbaGet("/enhanced-mba/validation-summary", Map.of("datasetId", datasetId));
        if (summary == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "datasetId", datasetId),
                    "Enhanced MBA validation summary unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "summary", summary)));
    }

    @GetMapping("/enhanced-mba/stability-summary")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getEnhancedMbaStabilitySummary(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId,
            @RequestParam(defaultValue = "50") int limit
    ) {
        JsonNode stab = aiServiceProxy.getEnhancedMbaGet(
                "/enhanced-mba/stability-summary",
                Map.of("datasetId", datasetId, "limit", limit)
        );
        if (stab == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "datasetId", datasetId),
                    "Enhanced MBA stability summary unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "stability", stab)));
    }

    @PostMapping("/enhanced-mba/compare")
    public ResponseEntity<ApiResponse<Map<String, Object>>> compareTraditionalVsEnhanced(
            @RequestBody Map<String, Object> body
    ) {
        JsonNode comparison = aiServiceProxy.forwardEnhancedMbaPost("/enhanced-mba/compare", body);
        if (comparison == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "reason", "Enhanced MBA comparison endpoint unavailable"),
                    "Enhanced MBA comparison unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "comparison", comparison)));
    }

    @PostMapping("/enhanced-mba/explain")
    public ResponseEntity<ApiResponse<Map<String, Object>>> explainEnhancedMba(
            @RequestBody Map<String, Object> body
    ) {
        Map<String, Object> payload = new HashMap<>(body);
        payload.put("includeAdminBreakdown", true);
        JsonNode explanation = aiServiceProxy.forwardEnhancedMbaPost("/enhanced-mba/explain", payload);
        if (explanation == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false),
                    "Enhanced MBA explanation unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "explanation", explanation)));
    }

    // --- Phase 12: Operational Model Lifecycle (Strictly isolated from frozen research artifacts) ---

    @GetMapping("/models/status")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getOperationalModelStatus() {
        JsonNode status = aiServiceProxy.getEnhancedMbaGet("/operational/status", null);
        if (status == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "lastRefreshStatus", "AI_SERVICE_UNAVAILABLE"),
                    "Operational model status unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "data", status)));
    }

    @PostMapping("/models/refresh")
    public ResponseEntity<ApiResponse<Map<String, Object>>> refreshOperationalModels() {
        JsonNode result = aiServiceProxy.forwardEnhancedMbaPost("/operational/refresh", Map.of());
        if (result == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "refreshed", false, "status", "AI_SERVICE_UNAVAILABLE"),
                    "Operational model refresh unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "data", result)));
    }

    @PostMapping("/models/rollback")
    public ResponseEntity<ApiResponse<Map<String, Object>>> rollbackOperationalModels() {
        JsonNode result = aiServiceProxy.forwardEnhancedMbaPost("/operational/rollback", Map.of());
        if (result == null) {
            return ResponseEntity.ok(ApiResponse.success(
                    Map.of("available", false, "rolledBack", false, "status", "AI_SERVICE_UNAVAILABLE"),
                    "Operational model rollback unavailable"
            ));
        }
        return ResponseEntity.ok(ApiResponse.success(Map.of("available", true, "data", result)));
    }
}
