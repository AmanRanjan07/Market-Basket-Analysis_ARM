package com.smartgrocery.order;

import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.order.dto.CreateOrderRequest;
import com.smartgrocery.order.dto.OrderDto;
import com.smartgrocery.security.UserPrincipal;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/orders")
@RequiredArgsConstructor
public class OrderController {

    private final OrderService orderService;

    @PostMapping
    public ResponseEntity<ApiResponse<OrderDto>> createOrder(@AuthenticationPrincipal UserPrincipal principal,
                                                             @Valid @RequestBody CreateOrderRequest request) {
        OrderDto order = orderService.checkoutAndCreateOrder(principal.getId(), request);
        return ResponseEntity.ok(ApiResponse.success(order, "Order placed successfully. Complete payment to confirm."));
    }

    @GetMapping
    public ResponseEntity<ApiResponse<Page<OrderDto>>> getOrders(
            @AuthenticationPrincipal UserPrincipal principal,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "10") int size
    ) {
        Pageable pageable = PageRequest.of(page, size);
        Page<OrderDto> orders = orderService.getUserOrders(principal.getId(), pageable);
        return ResponseEntity.ok(ApiResponse.success(orders));
    }

    @GetMapping("/{id}")
    public ResponseEntity<ApiResponse<OrderDto>> getOrderById(@AuthenticationPrincipal UserPrincipal principal,
                                                              @PathVariable Long id) {
        OrderDto order = orderService.getOrderById(principal.getId(), id);
        return ResponseEntity.ok(ApiResponse.success(order));
    }

    @PostMapping("/{id}/cancel")
    public ResponseEntity<ApiResponse<OrderDto>> cancelOrder(@AuthenticationPrincipal UserPrincipal principal,
                                                             @PathVariable Long id) {
        OrderDto order = orderService.cancelOrder(principal.getId(), id);
        return ResponseEntity.ok(ApiResponse.success(order, "Order cancelled successfully"));
    }
}
