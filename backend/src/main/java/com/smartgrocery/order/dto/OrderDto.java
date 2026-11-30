package com.smartgrocery.order.dto;

import com.smartgrocery.order.OrderStatus;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class OrderDto {
    private Long id;
    private String orderNumber;
    private Long userId;
    private BigDecimal subtotal;
    private BigDecimal deliveryFee;
    private BigDecimal discount;
    private BigDecimal totalAmount;
    private String currency;
    private OrderStatus orderStatus;
    private String shippingAddress;
    private String phone;
    private List<OrderItemDto> items;
    private String razorpayOrderId;
    private LocalDateTime createdAt;
}
