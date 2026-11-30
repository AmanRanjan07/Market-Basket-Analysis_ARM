package com.smartgrocery.intelligence;

import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.order.OrderStatus;
import com.smartgrocery.security.UserPrincipal;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Authenticated shopper-scoped Customer Intelligence endpoint.
 * Always derives customer identity exclusively from JWT principal (app_user:<id>)
 * and excludes cancelled/failed-payment orders without leaking other shoppers or synthetic profiles.
 */
@RestController
@RequestMapping("/api/intelligence")
@RequiredArgsConstructor
public class CustomerIntelligenceController {

    private final OrderRepository orderRepository;

    @GetMapping("/me")
    @PreAuthorize("hasAnyRole('USER', 'ADMIN')")
    @Transactional(readOnly = true)
    public ResponseEntity<ApiResponse<Map<String, Object>>> getMyIntelligenceProfile(
            @AuthenticationPrincipal UserPrincipal principal
    ) {
        String canonicalCustomerId = "app_user:" + principal.getId();
        List<Order> userOrders = orderRepository
                .findByUserIdOrderByCreatedAtDesc(principal.getId(), PageRequest.of(0, 500))
                .getContent();

        List<Order> eligibleOrders = userOrders.stream()
                .filter(o -> o.getOrderStatus() != OrderStatus.CANCELLED
                        && o.getOrderStatus() != OrderStatus.PAYMENT_FAILED
                        && o.getOrderStatus() != OrderStatus.PENDING_PAYMENT)
                .toList();

        int totalOrders = eligibleOrders.size();
        String tier = totalOrders == 0
                ? "NO_HISTORY"
                : (totalOrders < 5 ? "LIMITED_HISTORY" : "ESTABLISHED_HISTORY");

        BigDecimal totalSpend = eligibleOrders.stream()
                .map(Order::getTotalAmount)
                .filter(a -> a != null)
                .reduce(BigDecimal.ZERO, BigDecimal::add);

        BigDecimal avgOrderValue = totalOrders > 0
                ? totalSpend.divide(BigDecimal.valueOf(totalOrders), 2, RoundingMode.HALF_UP)
                : BigDecimal.ZERO;

        String explanation = switch (tier) {
            case "NO_HISTORY" -> "Based on products in your current basket.";
            case "LIMITED_HISTORY" -> "Based on products in your current basket alongside " + totalOrders + " completed BasketIQ order(s).";
            default -> "Informed by " + totalOrders + " completed BasketIQ orders and category preferences.";
        };

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("canonicalCustomerId", canonicalCustomerId);
        payload.put("isSynthetic", false);
        payload.put("historyTier", tier);
        payload.put("eligibleOrdersCount", totalOrders);
        payload.put("totalOrdersIncludingNonCompleted", userOrders.size());
        payload.put("totalSpend", totalSpend);
        payload.put("averageOrderValue", avgOrderValue);
        payload.put("coldStartExplanation", explanation);
        return ResponseEntity.ok(ApiResponse.success(payload));
    }
}
