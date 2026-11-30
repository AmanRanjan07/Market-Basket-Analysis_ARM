package com.smartgrocery.internal;

import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderItem;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductExternalMapping;
import com.smartgrocery.product.ProductExternalMappingRepository;
import com.smartgrocery.product.ProductRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Protected internal bridge for Python analytical ingestion.
 * Exports strictly pseudonymous customer identifiers ("app_user:<id>") and zero PII or payment secrets.
 */
@RestController
@RequestMapping("/api/internal/analytics")
@RequiredArgsConstructor
public class InternalAnalyticsController {

    private final OrderRepository orderRepository;
    private final ProductRepository productRepository;
    private final ProductExternalMappingRepository mappingRepository;

    @GetMapping("/catalogue")
    @Transactional(readOnly = true)
    public ResponseEntity<ApiResponse<List<Map<String, Object>>>> exportCatalogue() {
        List<Map<String, Object>> rows = productRepository.findAll(Sort.by("id").ascending()).stream()
                .map(this::toCatalogueRecord)
                .toList();
        return ResponseEntity.ok(ApiResponse.success(rows));
    }

    @GetMapping("/orders")
    @Transactional(readOnly = true)
    public ResponseEntity<ApiResponse<Map<String, Object>>> exportOrders(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "200") int size
    ) {
        if (page < 0 || size < 1 || size > 500) {
            throw new BadRequestException("Invalid pagination bounds: page >= 0, 1 <= size <= 500");
        }
        Page<Order> orderPage = orderRepository.findAll(PageRequest.of(page, size, Sort.by("id").ascending()));
        List<Map<String, Object>> orders = orderPage.getContent().stream()
                .map(this::toPseudonymousOrder)
                .toList();

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("orders", orders);
        payload.put("page", orderPage.getNumber());
        payload.put("size", orderPage.getSize());
        payload.put("totalElements", orderPage.getTotalElements());
        payload.put("totalPages", orderPage.getTotalPages());
        payload.put("last", orderPage.isLast());

        return ResponseEntity.ok(ApiResponse.success(payload));
    }

    @GetMapping("/mappings")
    @Transactional(readOnly = true)
    public ResponseEntity<ApiResponse<List<Map<String, Object>>>> exportMappings(
            @RequestParam(required = false) String sourceDataset
    ) {
        List<ProductExternalMapping> list = (sourceDataset != null && !sourceDataset.isBlank())
                ? mappingRepository.findBySourceDataset(sourceDataset.trim())
                : mappingRepository.findAll();
        List<Map<String, Object>> rows = list.stream().map(m -> {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("sourceDataset", m.getSourceDataset());
            row.put("externalProductId", m.getExternalProductId());
            row.put("externalProductName", m.getExternalProductName());
            row.put("canonicalProductId", m.getCanonicalProductId());
            row.put("productId", m.getProduct() != null ? m.getProduct().getId() : null);
            row.put("mappingMethod", m.getMappingMethod());
            row.put("confidence", m.getConfidence());
            row.put("verified", m.getVerified());
            row.put("provenance", m.getProvenance());
            return row;
        }).toList();
        return ResponseEntity.ok(ApiResponse.success(rows));
    }

    private Map<String, Object> toCatalogueRecord(Product p) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("id", p.getId());
        row.put("sku", p.getSku());
        row.put("name", p.getName());
        row.put("categoryId", p.getCategory() != null ? p.getCategory().getId() : null);
        row.put("categorySlug", p.getCategory() != null ? p.getCategory().getSlug() : null);
        row.put("categoryName", p.getCategory() != null ? p.getCategory().getName() : null);
        row.put("subcategory", p.getSubcategory());
        row.put("brand", p.getBrand());
        row.put("price", p.getPrice());
        row.put("costPrice", p.getCostPrice());
        row.put("costPriceSource", p.getCostPriceSource());
        row.put("unit", p.getUnit());
        row.put("packageQty", p.getPackageQty());
        row.put("packageUnit", p.getPackageUnit());
        row.put("stockQuantity", p.getStockQuantity());
        row.put("active", p.getActive());
        row.put("provenance", p.getProvenance());
        row.put("dietaryTags", p.getDietaryTags());
        return row;
    }

    private Map<String, Object> toPseudonymousOrder(Order order) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("orderId", order.getId());
        row.put("orderNumber", order.getOrderNumber());
        row.put("pseudonymousCustomerId", "app_user:" + order.getUser().getId());
        row.put("orderStatus", order.getOrderStatus().name());
        row.put("subtotal", order.getSubtotal());
        row.put("deliveryFee", order.getDeliveryFee());
        row.put("discount", order.getDiscount());
        row.put("totalAmount", order.getTotalAmount());
        row.put("currency", order.getCurrency());
        row.put("createdAt", order.getCreatedAt() != null ? order.getCreatedAt().toString() : null);
        List<Map<String, Object>> items = (order.getItems() == null ? List.<OrderItem>of() : order.getItems()).stream()
                .map(item -> {
                    Map<String, Object> itemMap = new LinkedHashMap<>();
                    itemMap.put("productId", item.getProduct() != null ? item.getProduct().getId() : null);
                    itemMap.put("sku", item.getProduct() != null ? item.getProduct().getSku() : null);
                    itemMap.put("productName", item.getProductNameSnapshot());
                    itemMap.put("unitPrice", item.getUnitPriceSnapshot());
                    itemMap.put("quantity", item.getQuantity());
                    itemMap.put("lineTotal", item.getLineTotal());
                    return itemMap;
                })
                .toList();
        row.put("items", items);
        return row;
    }
}
