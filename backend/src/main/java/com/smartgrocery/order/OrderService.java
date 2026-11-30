package com.smartgrocery.order;

import com.smartgrocery.cart.Cart;
import com.smartgrocery.cart.CartItem;
import com.smartgrocery.cart.CartRepository;
import com.smartgrocery.cart.CartService;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.common.ResourceNotFoundException;
import com.smartgrocery.order.dto.*;
import com.smartgrocery.payment.Payment;
import com.smartgrocery.payment.PaymentRepository;
import com.smartgrocery.payment.PaymentStatus;
import com.smartgrocery.payment.RazorpayService;
import com.smartgrocery.payment.dto.RazorpayVerifyRequest;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
public class OrderService {

    private final OrderRepository orderRepository;
    private final OrderItemRepository orderItemRepository;
    private final CartRepository cartRepository;
    private final CartService cartService;
    private final ProductRepository productRepository;
    private final UserRepository userRepository;
    private final PaymentRepository paymentRepository;
    private final RazorpayService razorpayService;

    @Transactional
    public OrderDto checkoutAndCreateOrder(Long userId, CreateOrderRequest request) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new ResourceNotFoundException("User not found: " + userId));

        Cart cart = cartRepository.findByUserId(userId)
                .orElseThrow(() -> new BadRequestException("User has no active cart."));

        if (cart.getItems() == null || cart.getItems().isEmpty()) {
            throw new BadRequestException("Your cart is empty. Add products before placing an order.");
        }

        BigDecimal subtotal = BigDecimal.ZERO;
        List<OrderItem> orderItems = new ArrayList<>();

        // Revalidate stock and calculate dynamic subtotal
        for (CartItem cartItem : cart.getItems()) {
            Product product = cartItem.getProduct();
            if (!Boolean.TRUE.equals(product.getActive()) || !Boolean.TRUE.equals(product.getStorefrontVisible())) {
                throw new BadRequestException("Product '" + product.getName() + "' is no longer available on the storefront.");
            }
            if (cartItem.getQuantity() > product.getStockQuantity()) {
                throw new BadRequestException("Insufficient stock for '" + product.getName() + "'. Available: " + product.getStockQuantity());
            }

            // Atomic conditional stock deduction to prevent concurrent negative inventory
            int updatedRows = productRepository.decrementStockIfAvailable(product.getId(), cartItem.getQuantity());
            if (updatedRows == 0) {
                throw new BadRequestException("Insufficient stock for '" + product.getName() + "' during checkout.");
            }

            BigDecimal lineTotal = product.getPrice().multiply(BigDecimal.valueOf(cartItem.getQuantity()));
            subtotal = subtotal.add(lineTotal);

            OrderItem orderItem = OrderItem.builder()
                    .product(product)
                    .productNameSnapshot(product.getName())
                    .unitPriceSnapshot(product.getPrice())
                    .quantity(cartItem.getQuantity())
                    .lineTotal(lineTotal)
                    .build();
            orderItems.add(orderItem);
        }

        BigDecimal deliveryFee = subtotal.compareTo(new BigDecimal("500.00")) >= 0 ? BigDecimal.ZERO : new BigDecimal("40.00");
        BigDecimal discount = BigDecimal.ZERO;
        BigDecimal totalAmount = subtotal.add(deliveryFee).subtract(discount);

        String datePrefix = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd"));
        String orderNumber = "ORD-" + datePrefix + "-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase();

        Order order = Order.builder()
                .orderNumber(orderNumber)
                .user(user)
                .subtotal(subtotal)
                .deliveryFee(deliveryFee)
                .discount(discount)
                .totalAmount(totalAmount)
                .currency("INR")
                .orderStatus(OrderStatus.PENDING_PAYMENT)
                .shippingAddress(request.getShippingAddress())
                .phone(request.getPhone())
                .build();

        Order savedOrder = orderRepository.save(order);

        for (OrderItem item : orderItems) {
            item.setOrder(savedOrder);
            orderItemRepository.save(item);
        }
        savedOrder.setItems(orderItems);

        // Initiate Razorpay Order
        String razorpayOrderId = razorpayService.createRazorpayOrder(totalAmount, "INR", orderNumber);

        Payment payment = Payment.builder()
                .order(savedOrder)
                .gateway("RAZORPAY")
                .gatewayOrderId(razorpayOrderId)
                .amount(totalAmount)
                .currency("INR")
                .paymentStatus(PaymentStatus.CREATED)
                .build();
        paymentRepository.save(payment);

        // Clear cart after creating pending order
        cartService.clearCart(userId);

        OrderDto dto = mapToDto(savedOrder);
        dto.setRazorpayOrderId(razorpayOrderId);
        return dto;
    }

    @Transactional
    public OrderDto verifyPayment(Long userId, RazorpayVerifyRequest request) {
        Order order = orderRepository.findById(request.getInternalOrderId())
                .orElseThrow(() -> new ResourceNotFoundException("Order not found: " + request.getInternalOrderId()));

        if (!order.getUser().getId().equals(userId)) {
            throw new AccessDeniedException("Order does not belong to the authenticated user.");
        }

        if (order.getOrderStatus() != OrderStatus.PENDING_PAYMENT) {
            throw new BadRequestException("Order is not in PENDING_PAYMENT state (Current status: " + order.getOrderStatus() + ")");
        }

        Payment payment = paymentRepository.findByOrderId(order.getId())
                .orElseThrow(() -> new ResourceNotFoundException("Payment record not found for order: " + order.getId()));

        if (payment.getPaymentStatus() != PaymentStatus.CREATED) {
            throw new BadRequestException("Payment is already finalized (Status: " + payment.getPaymentStatus() + ")");
        }

        if (payment.getGatewayOrderId() == null || !payment.getGatewayOrderId().equals(request.getRazorpayOrderId())) {
            throw new BadRequestException("Razorpay order ID does not match the order's payment record.");
        }

        if (payment.getAmount() == null || order.getTotalAmount() == null
                || payment.getAmount().compareTo(order.getTotalAmount()) != 0
                || !order.getCurrency().equalsIgnoreCase(payment.getCurrency())) {
            throw new BadRequestException("Payment amount or currency mismatch for order.");
        }

        if (paymentRepository.existsByGatewayPaymentId(request.getRazorpayPaymentId())) {
            throw new BadRequestException("Payment identifier has already been used.");
        }

        boolean valid = razorpayService.verifySignature(
                request.getRazorpayOrderId(),
                request.getRazorpayPaymentId(),
                request.getRazorpaySignature()
        );

        if (!valid) {
            markPaymentFailedAndRestoreStock(order, payment);
            throw new BadRequestException("Payment signature verification failed.");
        }

        payment.setGatewayPaymentId(request.getRazorpayPaymentId());
        payment.setGatewaySignature(request.getRazorpaySignature());
        payment.setPaymentStatus(PaymentStatus.SUCCESS);
        paymentRepository.save(payment);

        order.setOrderStatus(OrderStatus.CONFIRMED);
        Order updatedOrder = orderRepository.save(order);

        OrderDto dto = mapToDto(updatedOrder);
        dto.setRazorpayOrderId(payment.getGatewayOrderId());
        return dto;
    }

    @Transactional
    public void handleWebhookPaymentCaptured(String gatewayOrderId, String gatewayPaymentId, Long capturedAmountPaise, String currency) {
        if (gatewayOrderId == null || gatewayOrderId.isBlank() || gatewayPaymentId == null || gatewayPaymentId.isBlank()) {
            return;
        }
        if (paymentRepository.existsByGatewayPaymentId(gatewayPaymentId)) {
            log.info("Ignoring duplicate webhook capture for already-recorded paymentId {}", gatewayPaymentId);
            return;
        }
        var paymentOpt = paymentRepository.findByGatewayOrderId(gatewayOrderId);
        if (paymentOpt.isEmpty()) {
            return;
        }
        Payment payment = paymentOpt.get();
        Order order = payment.getOrder();

        if (payment.getPaymentStatus() == PaymentStatus.SUCCESS || order.getOrderStatus() != OrderStatus.PENDING_PAYMENT) {
            return;
        }

        if (capturedAmountPaise != null && payment.getAmount() != null) {
            long expectedPaise = payment.getAmount().multiply(BigDecimal.valueOf(100)).longValue();
            if (capturedAmountPaise != expectedPaise) {
                log.warn("Webhook captured amount mismatch for order {}: expected {} paise, got {}", order.getId(), expectedPaise, capturedAmountPaise);
                return;
            }
        }
        if (currency != null && !currency.isBlank() && !currency.equalsIgnoreCase(payment.getCurrency())) {
            log.warn("Webhook captured currency mismatch for order {}", order.getId());
            return;
        }

        payment.setGatewayPaymentId(gatewayPaymentId);
        payment.setPaymentStatus(PaymentStatus.SUCCESS);
        paymentRepository.save(payment);

        order.setOrderStatus(OrderStatus.CONFIRMED);
        orderRepository.save(order);
    }

    @Transactional
    public void handleWebhookPaymentFailed(String gatewayOrderId) {
        if (gatewayOrderId == null || gatewayOrderId.isBlank()) {
            return;
        }
        var paymentOpt = paymentRepository.findByGatewayOrderId(gatewayOrderId);
        if (paymentOpt.isEmpty()) {
            return;
        }
        Payment payment = paymentOpt.get();
        Order order = payment.getOrder();
        if (order.getOrderStatus() == OrderStatus.PENDING_PAYMENT && payment.getPaymentStatus() == PaymentStatus.CREATED) {
            markPaymentFailedAndRestoreStock(order, payment);
        }
    }

    private void markPaymentFailedAndRestoreStock(Order order, Payment payment) {
        if (order.getOrderStatus() != OrderStatus.PENDING_PAYMENT) {
            return;
        }
        restoreOrderStock(order);
        payment.setPaymentStatus(PaymentStatus.FAILED);
        paymentRepository.save(payment);
        order.setOrderStatus(OrderStatus.PAYMENT_FAILED);
        orderRepository.save(order);
    }

    private void restoreOrderStock(Order order) {
        if (order.getItems() == null) {
            return;
        }
        for (OrderItem item : order.getItems()) {
            if (item.getProduct() != null && item.getQuantity() != null && item.getQuantity() > 0) {
                productRepository.incrementStock(item.getProduct().getId(), item.getQuantity());
            }
        }
    }

    @Transactional
    public OrderDto cancelOrder(Long userId, Long orderId) {
        Order order = orderRepository.findById(orderId)
                .orElseThrow(() -> new ResourceNotFoundException("Order not found: " + orderId));

        if (!order.getUser().getId().equals(userId)) {
            throw new AccessDeniedException("Order does not belong to authenticated user.");
        }

        if (order.getOrderStatus() == OrderStatus.CANCELLED) {
            throw new BadRequestException("Order is already cancelled.");
        }
        if (!order.getOrderStatus().canTransitionTo(OrderStatus.CANCELLED)) {
            throw new BadRequestException("Order in status " + order.getOrderStatus() + " cannot be cancelled.");
        }

        restoreOrderStock(order);

        order.setOrderStatus(OrderStatus.CANCELLED);
        Order updated = orderRepository.save(order);
        return mapToDto(updated);
    }

    @Transactional(readOnly = true)
    public Page<OrderDto> getUserOrders(Long userId, Pageable pageable) {
        return orderRepository.findByUserIdOrderByCreatedAtDesc(userId, pageable)
                .map(this::mapToDto);
    }

    @Transactional(readOnly = true)
    public OrderDto getOrderById(Long userId, Long orderId) {
        Order order = orderRepository.findById(orderId)
                .orElseThrow(() -> new ResourceNotFoundException("Order not found: " + orderId));

        if (!order.getUser().getId().equals(userId)) {
            throw new AccessDeniedException("Order does not belong to user.");
        }

        return mapToDto(order);
    }

    public OrderDto mapToDto(Order order) {
        List<OrderItemDto> itemDtos = (order.getItems() != null ? order.getItems() : new ArrayList<OrderItem>()).stream()
                .map(item -> OrderItemDto.builder()
                        .id(item.getId())
                        .productId(item.getProduct() != null ? item.getProduct().getId() : null)
                        .productName(item.getProductNameSnapshot())
                        .unitPrice(item.getUnitPriceSnapshot())
                        .quantity(item.getQuantity())
                        .lineTotal(item.getLineTotal())
                        .build())
                .collect(Collectors.toList());

        String razorpayOrderId = null;
        var paymentOpt = paymentRepository.findByOrderId(order.getId());
        if (paymentOpt.isPresent()) {
            razorpayOrderId = paymentOpt.get().getGatewayOrderId();
        }

        return OrderDto.builder()
                .id(order.getId())
                .orderNumber(order.getOrderNumber())
                .userId(order.getUser().getId())
                .subtotal(order.getSubtotal())
                .deliveryFee(order.getDeliveryFee())
                .discount(order.getDiscount())
                .totalAmount(order.getTotalAmount())
                .currency(order.getCurrency())
                .orderStatus(order.getOrderStatus())
                .shippingAddress(order.getShippingAddress())
                .phone(order.getPhone())
                .items(itemDtos)
                .razorpayOrderId(razorpayOrderId)
                .createdAt(order.getCreatedAt())
                .build();
    }
}
