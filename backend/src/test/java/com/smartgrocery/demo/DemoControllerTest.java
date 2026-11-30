package com.smartgrocery.demo;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.security.UserPrincipal;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.authentication;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class DemoControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private OrderRepository orderRepository;

    @Autowired
    private DemoService demoService;

    @Test
    void unauthenticatedUserCannotSimulatePurchase() throws Exception {
        mockMvc.perform(post("/api/demo/simulate-purchase")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"items\":[{\"productId\":1,\"quantity\":1}]}"))
                .andExpect(status().isForbidden());
    }

    @Autowired
    private DemoTransactionRepository demoTransactionRepository;

    @org.junit.jupiter.api.AfterEach
    void cleanupDemoRows() {
        demoTransactionRepository.deleteAll();
    }

    @Autowired
    private com.smartgrocery.category.CategoryRepository categoryRepository;

    @Test
    void simulatePurchaseIsIdempotentAndIsolatedFromRealOrdersAndStock() throws Exception {
        User user = userRepository.findAll().stream().findFirst().orElseGet(() -> userRepository.save(
                User.builder()
                        .name("Demo Test User")
                        .email("demotest@basketiq.local")
                        .passwordHash("hashed")
                        .build()
        ));
        UserPrincipal principal = UserPrincipal.create(user);
        var auth = new UsernamePasswordAuthenticationToken(principal, null, principal.getAuthorities());

        Product product = productRepository.findAll().stream().findFirst().orElseGet(() -> {
            var cat = categoryRepository.findAll().stream().findFirst().orElseGet(() ->
                    categoryRepository.save(com.smartgrocery.category.Category.builder()
                            .name("Staples")
                            .slug("staples-essentials")
                            .displayOrder(1)
                            .active(true)
                            .build())
            );
            return productRepository.save(Product.builder()
                    .sku("BIQ-001")
                    .name("Test Basmati Rice")
                    .slug("test-basmati-rice")
                    .price(new java.math.BigDecimal("245.00"))
                    .unit("1 kg")
                    .stockQuantity(50)
                    .category(cat)
                    .active(true)
                    .build());
        });
        int initialStock = product.getStockQuantity();
        long initialOrderCount = orderRepository.count();

        String payload = objectMapper.writeValueAsString(Map.of(
                "items", List.of(Map.of("productId", product.getId(), "quantity", 2)),
                "demoProfileKey", "DEMO_NEW",
                "idempotencyKey", "test-idemp-14-4"
        ));

        mockMvc.perform(post("/api/demo/simulate-purchase")
                        .with(authentication(auth))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.status").value("DEMO_SIMULATED"))
                .andExpect(jsonPath("$.data.idempotentReplay").value(false))
                .andExpect(jsonPath("$.data.updatedEligibleOrdersCount").value(1));

        // Idempotent replay returns same transaction cleanly
        mockMvc.perform(post("/api/demo/simulate-purchase")
                        .with(authentication(auth))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.idempotentReplay").value(true));

        // Real production orders and product stock remain untouched
        assertEquals(initialOrderCount, orderRepository.count());
        assertEquals(initialStock, productRepository.findById(product.getId()).orElseThrow().getStockQuantity());
    }

    @Test
    void deterministicProfilesDifferentiateColdStartVsEstablished() throws Exception {
        mockMvc.perform(get("/api/demo/profiles"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].historyTier").value("NO_HISTORY"))
                .andExpect(jsonPath("$.data[1].historyTier").value("LIMITED_HISTORY"))
                .andExpect(jsonPath("$.data[2].historyTier").value("ESTABLISHED_HISTORY"));
    }
}
