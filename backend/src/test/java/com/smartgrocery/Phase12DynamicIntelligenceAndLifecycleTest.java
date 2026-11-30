package com.smartgrocery;

import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderItem;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.order.OrderStatus;
import com.smartgrocery.product.CatalogueSeederService;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.security.JwtUtils;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.math.BigDecimal;
import java.util.List;

import static org.hamcrest.Matchers.is;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class Phase12DynamicIntelligenceAndLifecycleTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private CatalogueSeederService seederService;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private OrderRepository orderRepository;

    @Autowired
    private JwtUtils jwtUtils;

    @BeforeEach
    void setup() {
        seederService.seedDefaultCatalogue(false);
    }

    @Test
    void liveCustomerOrdersUpdateIntelligenceTierAndExcludeCancelledOrders() throws Exception {
        User userA = userRepository.save(User.builder()
                .name("Customer Alpha")
                .email("alpha-" + System.nanoTime() + "@example.com")
                .passwordHash("hash")
                .role("ROLE_USER")
                .build());
        User userB = userRepository.save(User.builder()
                .name("Customer Beta")
                .email("beta-" + System.nanoTime() + "@example.com")
                .passwordHash("hash")
                .role("ROLE_USER")
                .build());

        String tokenA = jwtUtils.generateToken(userA.getId(), userA.getEmail(), userA.getRole());
        String tokenB = jwtUtils.generateToken(userB.getId(), userB.getEmail(), userB.getRole());

        // Initially both are NO_HISTORY
        mockMvc.perform(get("/api/intelligence/me").header("Authorization", "Bearer " + tokenA))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.historyTier", is("NO_HISTORY")))
                .andExpect(jsonPath("$.data.eligibleOrdersCount", is(0)));

        Product ghee = productRepository.findBySku("BIQ-095").orElseThrow();

        // User A completes 2 valid CONFIRMED orders; User B has only a CANCELLED order
        for (int i = 1; i <= 2; i++) {
            Order ord = Order.builder()
                    .orderNumber("ORD-P12-A-" + System.nanoTime() + "-" + i)
                    .user(userA)
                    .subtotal(ghee.getPrice())
                    .deliveryFee(BigDecimal.ZERO)
                    .discount(BigDecimal.ZERO)
                    .totalAmount(ghee.getPrice())
                    .currency("INR")
                    .orderStatus(OrderStatus.CONFIRMED)
                    .shippingAddress("Campus Block A")
                    .phone("9999999991")
                    .build();
            ord.setItems(List.of(OrderItem.builder()
                    .order(ord)
                    .product(ghee)
                    .productNameSnapshot(ghee.getName())
                    .unitPriceSnapshot(ghee.getPrice())
                    .quantity(1)
                    .lineTotal(ghee.getPrice())
                    .build()));
            orderRepository.save(ord);
        }

        Order cancelledB = Order.builder()
                .orderNumber("ORD-P12-B-CAN-" + System.nanoTime())
                .user(userB)
                .subtotal(ghee.getPrice())
                .deliveryFee(BigDecimal.ZERO)
                .discount(BigDecimal.ZERO)
                .totalAmount(ghee.getPrice())
                .currency("INR")
                .orderStatus(OrderStatus.CANCELLED)
                .shippingAddress("Campus Block B")
                .phone("9999999992")
                .build();
        orderRepository.save(cancelledB);

        mockMvc.perform(get("/api/intelligence/me").header("Authorization", "Bearer " + tokenA))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.historyTier", is("LIMITED_HISTORY")))
                .andExpect(jsonPath("$.data.eligibleOrdersCount", is(2)))
                .andExpect(jsonPath("$.data.canonicalCustomerId", is("app_user:" + userA.getId())));

        mockMvc.perform(get("/api/intelligence/me").header("Authorization", "Bearer " + tokenB))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.historyTier", is("NO_HISTORY")))
                .andExpect(jsonPath("$.data.eligibleOrdersCount", is(0)));
    }

    @Test
    void operationalModelEndpointsRequireAdminRole() throws Exception {
        User shopper = userRepository.save(User.builder()
                .name("Normal Shopper")
                .email("shopper-" + System.nanoTime() + "@example.com")
                .passwordHash("hash")
                .role("ROLE_USER")
                .build());
        String shopperToken = jwtUtils.generateToken(shopper.getId(), shopper.getEmail(), shopper.getRole());

        mockMvc.perform(get("/api/admin/models/status"))
                .andExpect(status().is4xxClientError());

        mockMvc.perform(post("/api/admin/models/refresh").header("Authorization", "Bearer " + shopperToken))
                .andExpect(status().isForbidden());
    }
}
