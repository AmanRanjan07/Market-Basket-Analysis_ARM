package com.smartgrocery.order;

import com.smartgrocery.cart.Cart;
import com.smartgrocery.cart.CartItem;
import com.smartgrocery.cart.CartRepository;
import com.smartgrocery.cart.CartService;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.order.dto.CreateOrderRequest;
import com.smartgrocery.order.dto.OrderDto;
import com.smartgrocery.payment.Payment;
import com.smartgrocery.payment.PaymentRepository;
import com.smartgrocery.payment.PaymentStatus;
import com.smartgrocery.payment.RazorpayService;
import com.smartgrocery.payment.dto.RazorpayVerifyRequest;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.access.AccessDeniedException;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class OrderServiceTest {

    @Mock
    private OrderRepository orderRepository;

    @Mock
    private OrderItemRepository orderItemRepository;

    @Mock
    private CartRepository cartRepository;

    @Mock
    private CartService cartService;

    @Mock
    private ProductRepository productRepository;

    @Mock
    private UserRepository userRepository;

    @Mock
    private PaymentRepository paymentRepository;

    @Mock
    private RazorpayService razorpayService;

    @InjectMocks
    private OrderService orderService;

    private User sampleUser;
    private Cart sampleCart;
    private Product sampleProduct;

    @BeforeEach
    void setUp() {
        sampleUser = User.builder().id(1L).email("user@example.com").name("User").build();
        sampleProduct = Product.builder()
                .id(50L)
                .name("Basmati Rice")
                .price(new BigDecimal("150.00"))
                .stockQuantity(20)
                .active(true)
                .build();

        CartItem cartItem = CartItem.builder()
                .id(5L)
                .product(sampleProduct)
                .quantity(2)
                .build();

        sampleCart = Cart.builder()
                .id(1L)
                .user(sampleUser)
                .items(new ArrayList<>(List.of(cartItem)))
                .build();
    }

    @Test
    void testCheckoutAndCreateOrder_Success() {
        CreateOrderRequest request = CreateOrderRequest.builder()
                .shippingAddress("221B Baker St")
                .phone("9876543210")
                .build();

        when(userRepository.findById(1L)).thenReturn(Optional.of(sampleUser));
        when(cartRepository.findByUserId(1L)).thenReturn(Optional.of(sampleCart));
        when(productRepository.decrementStockIfAvailable(50L, 2)).thenReturn(1);
        when(orderRepository.save(any(Order.class))).thenAnswer(invocation -> {
            Order o = invocation.getArgument(0);
            o.setId(100L);
            return o;
        });
        when(razorpayService.createRazorpayOrder(any(BigDecimal.class), eq("INR"), anyString()))
                .thenReturn("order_rzp_12345");

        OrderDto orderDto = orderService.checkoutAndCreateOrder(1L, request);

        assertNotNull(orderDto);
        assertEquals(OrderStatus.PENDING_PAYMENT, orderDto.getOrderStatus());
        assertEquals("order_rzp_12345", orderDto.getRazorpayOrderId());
        verify(productRepository, times(1)).decrementStockIfAvailable(50L, 2);
        verify(cartService, times(1)).clearCart(1L);
    }

    @Test
    void testCheckoutAndCreateOrder_ConcurrentStockExhausted_ThrowsBadRequest() {
        CreateOrderRequest request = CreateOrderRequest.builder()
                .shippingAddress("221B Baker St")
                .phone("9876543210")
                .build();

        when(userRepository.findById(1L)).thenReturn(Optional.of(sampleUser));
        when(cartRepository.findByUserId(1L)).thenReturn(Optional.of(sampleCart));
        when(productRepository.decrementStockIfAvailable(50L, 2)).thenReturn(0);

        assertThrows(BadRequestException.class, () -> orderService.checkoutAndCreateOrder(1L, request));
        verify(orderRepository, never()).save(any());
    }

    @Test
    void testVerifyPayment_Success() {
        Order order = Order.builder()
                .id(100L)
                .user(sampleUser)
                .totalAmount(new BigDecimal("340.00"))
                .currency("INR")
                .orderStatus(OrderStatus.PENDING_PAYMENT)
                .build();

        Payment payment = Payment.builder()
                .order(order)
                .gatewayOrderId("order_rzp_12345")
                .amount(new BigDecimal("340.00"))
                .currency("INR")
                .paymentStatus(PaymentStatus.CREATED)
                .build();

        when(orderRepository.findById(100L)).thenReturn(Optional.of(order));
        when(paymentRepository.findByOrderId(100L)).thenReturn(Optional.of(payment));
        when(paymentRepository.existsByGatewayPaymentId("pay_999")).thenReturn(false);
        when(razorpayService.verifySignature("order_rzp_12345", "pay_999", "sig_valid")).thenReturn(true);
        when(orderRepository.save(any(Order.class))).thenReturn(order);

        RazorpayVerifyRequest verifyRequest = RazorpayVerifyRequest.builder()
                .internalOrderId(100L)
                .razorpayOrderId("order_rzp_12345")
                .razorpayPaymentId("pay_999")
                .razorpaySignature("sig_valid")
                .build();

        OrderDto result = orderService.verifyPayment(1L, verifyRequest);

        assertNotNull(result);
        assertEquals(OrderStatus.CONFIRMED, order.getOrderStatus());
        assertEquals(PaymentStatus.SUCCESS, payment.getPaymentStatus());
    }

    @Test
    void testVerifyPayment_CrossOrderGatewayIdMismatch_Rejected() {
        Order order = Order.builder()
                .id(100L)
                .user(sampleUser)
                .totalAmount(new BigDecimal("500.00"))
                .currency("INR")
                .orderStatus(OrderStatus.PENDING_PAYMENT)
                .build();

        Payment payment = Payment.builder()
                .order(order)
                .gatewayOrderId("order_rzp_LEGIT_100")
                .amount(new BigDecimal("500.00"))
                .currency("INR")
                .paymentStatus(PaymentStatus.CREATED)
                .build();

        when(orderRepository.findById(100L)).thenReturn(Optional.of(order));
        when(paymentRepository.findByOrderId(100L)).thenReturn(Optional.of(payment));

        RazorpayVerifyRequest verifyRequest = RazorpayVerifyRequest.builder()
                .internalOrderId(100L)
                .razorpayOrderId("order_rzp_CHEAP_99")
                .razorpayPaymentId("pay_999")
                .razorpaySignature("sig_for_cheap_order")
                .build();

        assertThrows(BadRequestException.class, () -> orderService.verifyPayment(1L, verifyRequest));
        assertEquals(OrderStatus.PENDING_PAYMENT, order.getOrderStatus());
        verify(razorpayService, never()).verifySignature(any(), any(), any());
    }

    @Test
    void testVerifyPayment_UnauthorizedUser_ThrowsAccessDenied() {
        Order order = Order.builder()
                .id(100L)
                .user(sampleUser)
                .orderStatus(OrderStatus.PENDING_PAYMENT)
                .build();

        when(orderRepository.findById(100L)).thenReturn(Optional.of(order));

        RazorpayVerifyRequest verifyRequest = RazorpayVerifyRequest.builder()
                .internalOrderId(100L)
                .razorpayOrderId("order_rzp_12345")
                .razorpayPaymentId("pay_999")
                .razorpaySignature("sig")
                .build();

        assertThrows(AccessDeniedException.class, () -> orderService.verifyPayment(999L, verifyRequest));
    }

    @Test
    void testVerifyPayment_DuplicatePaymentId_Rejected() {
        Order order = Order.builder()
                .id(100L)
                .user(sampleUser)
                .totalAmount(new BigDecimal("340.00"))
                .currency("INR")
                .orderStatus(OrderStatus.PENDING_PAYMENT)
                .build();

        Payment payment = Payment.builder()
                .order(order)
                .gatewayOrderId("order_rzp_12345")
                .amount(new BigDecimal("340.00"))
                .currency("INR")
                .paymentStatus(PaymentStatus.CREATED)
                .build();

        when(orderRepository.findById(100L)).thenReturn(Optional.of(order));
        when(paymentRepository.findByOrderId(100L)).thenReturn(Optional.of(payment));
        when(paymentRepository.existsByGatewayPaymentId("pay_reused")).thenReturn(true);

        RazorpayVerifyRequest verifyRequest = RazorpayVerifyRequest.builder()
                .internalOrderId(100L)
                .razorpayOrderId("order_rzp_12345")
                .razorpayPaymentId("pay_reused")
                .razorpaySignature("sig")
                .build();

        assertThrows(BadRequestException.class, () -> orderService.verifyPayment(1L, verifyRequest));
    }

    @Test
    void testVerifyPayment_InvalidSignature_RestoresStockAndFailsOrder() {
        Order order = Order.builder()
                .id(100L)
                .user(sampleUser)
                .totalAmount(new BigDecimal("340.00"))
                .currency("INR")
                .orderStatus(OrderStatus.PENDING_PAYMENT)
                .items(new ArrayList<>(List.of(OrderItem.builder().product(sampleProduct).quantity(2).build())))
                .build();

        Payment payment = Payment.builder()
                .order(order)
                .gatewayOrderId("order_rzp_12345")
                .amount(new BigDecimal("340.00"))
                .currency("INR")
                .paymentStatus(PaymentStatus.CREATED)
                .build();

        when(orderRepository.findById(100L)).thenReturn(Optional.of(order));
        when(paymentRepository.findByOrderId(100L)).thenReturn(Optional.of(payment));
        when(paymentRepository.existsByGatewayPaymentId("pay_999")).thenReturn(false);
        when(razorpayService.verifySignature("order_rzp_12345", "pay_999", "bad_sig")).thenReturn(false);

        RazorpayVerifyRequest verifyRequest = RazorpayVerifyRequest.builder()
                .internalOrderId(100L)
                .razorpayOrderId("order_rzp_12345")
                .razorpayPaymentId("pay_999")
                .razorpaySignature("bad_sig")
                .build();

        assertThrows(BadRequestException.class, () -> orderService.verifyPayment(1L, verifyRequest));
        assertEquals(OrderStatus.PAYMENT_FAILED, order.getOrderStatus());
        assertEquals(PaymentStatus.FAILED, payment.getPaymentStatus());
        verify(productRepository, times(1)).incrementStock(50L, 2);
    }

    @Test
    void testHandleWebhookPaymentFailed_RestoresStockOnce() {
        Order order = Order.builder()
                .id(100L)
                .user(sampleUser)
                .orderStatus(OrderStatus.PENDING_PAYMENT)
                .items(new ArrayList<>(List.of(OrderItem.builder().product(sampleProduct).quantity(3).build())))
                .build();
        Payment payment = Payment.builder()
                .order(order)
                .gatewayOrderId("order_rzp_12345")
                .paymentStatus(PaymentStatus.CREATED)
                .build();

        when(paymentRepository.findByGatewayOrderId("order_rzp_12345")).thenReturn(Optional.of(payment));

        orderService.handleWebhookPaymentFailed("order_rzp_12345");
        // Second duplicate call after state moved to PAYMENT_FAILED must not restore stock again
        orderService.handleWebhookPaymentFailed("order_rzp_12345");

        assertEquals(OrderStatus.PAYMENT_FAILED, order.getOrderStatus());
        verify(productRepository, times(1)).incrementStock(50L, 3);
    }

    @Test
    void testCancelOrder_RestoresStock() {
        Order order = Order.builder()
                .id(100L)
                .user(sampleUser)
                .orderStatus(OrderStatus.CONFIRMED)
                .items(new ArrayList<>())
                .build();

        OrderItem orderItem = OrderItem.builder()
                .order(order)
                .product(sampleProduct)
                .quantity(3)
                .build();
        order.getItems().add(orderItem);

        when(orderRepository.findById(100L)).thenReturn(Optional.of(order));
        when(orderRepository.save(any(Order.class))).thenReturn(order);

        OrderDto cancelled = orderService.cancelOrder(1L, 100L);

        assertEquals(OrderStatus.CANCELLED, cancelled.getOrderStatus());
        verify(productRepository, times(1)).incrementStock(50L, 3);
    }
}
