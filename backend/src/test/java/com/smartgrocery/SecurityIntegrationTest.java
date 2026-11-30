package com.smartgrocery;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.smartgrocery.ai.AiServiceProxy;
import com.smartgrocery.cart.CartRepository;
import com.smartgrocery.category.Category;
import com.smartgrocery.category.CategoryRepository;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderItem;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.order.OrderStatus;
import com.smartgrocery.payment.Payment;
import com.smartgrocery.payment.PaymentRepository;
import com.smartgrocery.payment.PaymentStatus;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.security.JwtUtils;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class SecurityIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private CategoryRepository categoryRepository;

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private OrderRepository orderRepository;

    @Autowired
    private PaymentRepository paymentRepository;

    @Autowired
    private CartRepository cartRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JwtUtils jwtUtils;

    @MockBean
    private AiServiceProxy aiServiceProxy;

    private final ObjectMapper objectMapper = new ObjectMapper();

    private User customer1;
    private User customer2;
    private User adminUser;
    private String customer1Token;
    private String customer2Token;
    private String adminToken;
    private Product product;

    @BeforeEach
    void setUp() {
        paymentRepository.deleteAll();
        orderRepository.deleteAll();
        cartRepository.deleteAll();
        productRepository.deleteAll();
        categoryRepository.deleteAll();
        userRepository.deleteAll();

        customer1 = userRepository.save(User.builder()
                .name("Customer One")
                .email("c1@basketiq.test")
                .passwordHash(passwordEncoder.encode("TestPass@123"))
                .role("ROLE_USER")
                .build());
        customer2 = userRepository.save(User.builder()
                .name("Customer Two")
                .email("c2@basketiq.test")
                .passwordHash(passwordEncoder.encode("TestPass@123"))
                .role("ROLE_USER")
                .build());
        adminUser = userRepository.save(User.builder()
                .name("Admin User")
                .email("admin@basketiq.test")
                .passwordHash(passwordEncoder.encode("AdminPass@123"))
                .role("ROLE_ADMIN")
                .build());

        customer1Token = jwtUtils.generateToken(customer1.getId(), customer1.getEmail(), customer1.getRole());
        customer2Token = jwtUtils.generateToken(customer2.getId(), customer2.getEmail(), customer2.getRole());
        adminToken = jwtUtils.generateToken(adminUser.getId(), adminUser.getEmail(), adminUser.getRole());

        Category cat = categoryRepository.save(Category.builder().name("Staples").description("Staple items").build());
        product = productRepository.save(Product.builder()
                .name("Aged Basmati Rice")
                .category(cat)
                .brand("BasketIQ Select")
                .price(new BigDecimal("140.00"))
                .unit("1 kg")
                .stockQuantity(25)
                .active(true)
                .build());
    }

    @Test
    void internalEndpointsRequireValidSecret() throws Exception {
        mockMvc.perform(get("/api/internal/products/search").param("q", "rice"))
                .andExpect(status().isUnauthorized());

        mockMvc.perform(get("/api/internal/products/search")
                        .header("X-Internal-Secret", "wrong-secret")
                        .param("q", "rice"))
                .andExpect(status().isUnauthorized());

        mockMvc.perform(get("/api/internal/products/search")
                        .header("X-Internal-Secret", "test-only-internal-service-secret-key")
                        .param("q", "rice"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true));
    }

    @Test
    void webhookRejectsMissingAndInvalidSignaturesAndHandlesIdempotentValidWebhook() throws Exception {
        Order order = orderRepository.save(Order.builder()
                .orderNumber("ORD-TEST-001")
                .user(customer1)
                .subtotal(new BigDecimal("140.00"))
                .deliveryFee(new BigDecimal("40.00"))
                .discount(BigDecimal.ZERO)
                .totalAmount(new BigDecimal("180.00"))
                .currency("INR")
                .orderStatus(OrderStatus.PENDING_PAYMENT)
                .build());
        paymentRepository.save(Payment.builder()
                .order(order)
                .gatewayOrderId("order_rzp_hook_1")
                .amount(new BigDecimal("180.00"))
                .currency("INR")
                .paymentStatus(PaymentStatus.CREATED)
                .build());

        String payload = """
                {"id":"evt_test_001","event":"payment.captured","payload":{"payment":{"entity":{"id":"pay_rzp_1","order_id":"order_rzp_hook_1","amount":18000,"currency":"INR"}}}}
                """.trim();

        // Missing signature -> 400
        mockMvc.perform(post("/api/payments/razorpay/webhook")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isBadRequest());

        // Invalid signature -> 401
        mockMvc.perform(post("/api/payments/razorpay/webhook")
                        .header("X-Razorpay-Signature", "invalid_hmac_hex")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isUnauthorized());

        // Valid signature -> 200 and order confirmed
        String validSig = hmacSha256(payload, "test_only_razorpay_webhook_secret");
        mockMvc.perform(post("/api/payments/razorpay/webhook")
                        .header("X-Razorpay-Signature", validSig)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isOk())
                .andExpect(content().string("Webhook processed"));

        assertEquals(OrderStatus.CONFIRMED, orderRepository.findById(order.getId()).orElseThrow().getOrderStatus());

        // Duplicate delivery -> idempotent
        mockMvc.perform(post("/api/payments/razorpay/webhook")
                        .header("X-Razorpay-Signature", validSig)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isOk())
                .andExpect(content().string("Already processed"));
    }

    @Test
    void crossUserOrderAccessAndPaymentVerificationRejected() throws Exception {
        Order order = orderRepository.save(Order.builder()
                .orderNumber("ORD-TEST-002")
                .user(customer1)
                .subtotal(new BigDecimal("140.00"))
                .deliveryFee(new BigDecimal("40.00"))
                .discount(BigDecimal.ZERO)
                .totalAmount(new BigDecimal("180.00"))
                .currency("INR")
                .orderStatus(OrderStatus.PENDING_PAYMENT)
                .items(List.of())
                .build());
        paymentRepository.save(Payment.builder()
                .order(order)
                .gatewayOrderId("order_sim_legit_2")
                .amount(new BigDecimal("180.00"))
                .currency("INR")
                .paymentStatus(PaymentStatus.CREATED)
                .build());

        // Customer 2 cannot read Customer 1's order -> 403
        mockMvc.perform(get("/api/orders/" + order.getId())
                        .header("Authorization", "Bearer " + customer2Token))
                .andExpect(status().isForbidden());

        // Customer 2 cannot verify Customer 1's payment -> 403
        String verifyBody = objectMapper.writeValueAsString(Map.of(
                "internalOrderId", order.getId(),
                "razorpayOrderId", "order_sim_legit_2",
                "razorpayPaymentId", "pay_sim_2",
                "razorpaySignature", "test_signature"
        ));
        mockMvc.perform(post("/api/payments/razorpay/verify")
                        .header("Authorization", "Bearer " + customer2Token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(verifyBody))
                .andExpect(status().isForbidden());
    }

    @Test
    void guestCannotSpoofUserIdOnAiChat() throws Exception {
        ObjectNode mockReply = objectMapper.createObjectNode().put("reply", "Hello from mock");
        when(aiServiceProxy.forwardChat(anyMap())).thenReturn(mockReply);

        mockMvc.perform(post("/api/ai/chat")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"message\":\"rice\",\"userId\":1}"))
                .andExpect(status().isOk());

        @SuppressWarnings("unchecked")
        ArgumentCaptor<Map<String, Object>> captor = ArgumentCaptor.forClass(Map.class);
        verify(aiServiceProxy).forwardChat(captor.capture());
        assertFalse(captor.getValue().containsKey("userId"));
    }

    @Test
    void adminAuthorizationAndValidationEnforced() throws Exception {
        // Customer cannot access admin analytics -> 403
        mockMvc.perform(get("/api/admin/analytics")
                        .header("Authorization", "Bearer " + customer1Token))
                .andExpect(status().isForbidden());

        // Admin sending negative price/stock -> 400
        String invalidProduct = objectMapper.writeValueAsString(Map.of(
                "name", "Test Item",
                "categoryId", product.getCategory().getId(),
                "price", -10,
                "unit", "1 kg",
                "stockQuantity", -5
        ));
        mockMvc.perform(post("/api/admin/products")
                        .header("Authorization", "Bearer " + adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(invalidProduct))
                .andExpect(status().isBadRequest());
    }

    @Test
    void productSortAllowlistAndCartCreationWorkSafely() throws Exception {
        mockMvc.perform(get("/api/products").param("sortBy", "nonExistentField"))
                .andExpect(status().isBadRequest());

        mockMvc.perform(get("/api/products").param("sortDir", "sideways"))
                .andExpect(status().isBadRequest());

        // Cart retrieval creates missing cart in writable transaction cleanly
        mockMvc.perform(get("/api/cart")
                        .header("Authorization", "Bearer " + customer1Token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true));
    }

    private String hmacSha256(String data, String secret) throws Exception {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        byte[] bytes = mac.doFinal(data.getBytes(StandardCharsets.UTF_8));
        StringBuilder sb = new StringBuilder();
        for (byte b : bytes) {
            sb.append(String.format("%02x", b));
        }
        return sb.toString();
    }
}
