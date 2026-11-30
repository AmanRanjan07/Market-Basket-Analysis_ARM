package com.smartgrocery;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.smartgrocery.ai.AiServiceProxy;
import com.smartgrocery.category.Category;
import com.smartgrocery.category.CategoryRepository;
import com.smartgrocery.config.AppProperties;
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
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Transactional
class Phase8AssistantIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private CategoryRepository categoryRepository;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private JwtUtils jwtUtils;

    @Autowired
    private AppProperties appProperties;

    @MockBean
    private AiServiceProxy aiServiceProxy;

    private Product activeProduct;
    private Product inactiveProduct;
    private String customerToken;
    private String adminToken;

    @BeforeEach
    void setupFixtures() {
        Category cat = categoryRepository.findAll().stream().findFirst().orElseGet(() ->
                categoryRepository.save(Category.builder()
                        .name("Dairy & Breakfast")
                        .slug("dairy-breakfast")
                        .active(true)
                        .build())
        );

        activeProduct = productRepository.findBySku("BIQ-060").orElseGet(() ->
                productRepository.save(Product.builder()
                        .sku("BIQ-060")
                        .name("Fresh Malai Cottage Paneer — 200 g")
                        .slug("fresh-malai-cottage-paneer-phase8-test")
                        .category(cat)
                        .subcategory("Paneer")
                        .price(new BigDecimal("95.00"))
                        .costPrice(new BigDecimal("72.00"))
                        .costPriceSource("SYNTHETIC_DEMO")
                        .unit("200 g")
                        .stockQuantity(25)
                        .active(true)
                        .dietaryTags("VEGETARIAN,GLUTEN_FREE")
                        .build())
        );

        inactiveProduct = productRepository.save(Product.builder()
                .sku("BIQ-INACTIVE-P8")
                .name("Discontinued Seasonal Spice Mix")
                .slug("discontinued-spice-p8")
                .category(cat)
                .price(new BigDecimal("49.00"))
                .costPrice(new BigDecimal("35.00"))
                .costPriceSource("SYNTHETIC_DEMO")
                .unit("100 g")
                .stockQuantity(0)
                .active(false)
                .build());

        User customer = userRepository.save(User.builder()
                .name("Phase8 Customer")
                .email("phase8_cust_" + System.nanoTime() + "@basketiq.in")
                .passwordHash("hashed_pw")
                .role("ROLE_USER")
                .build());

        User admin = userRepository.save(User.builder()
                .name("Phase8 Admin")
                .email("phase8_admin_" + System.nanoTime() + "@basketiq.in")
                .passwordHash("hashed_pw")
                .role("ROLE_ADMIN")
                .build());

        customerToken = jwtUtils.generateToken(customer.getId(), customer.getEmail(), customer.getRole());
        adminToken = jwtUtils.generateToken(admin.getId(), admin.getEmail(), admin.getRole());
    }

    @Test
    void publicAndInternalCatalogueEndpointsRedactCostPriceFields() throws Exception {
        mockMvc.perform(get("/api/products").param("page", "0").param("size", "5"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.content[0].costPrice").doesNotExist())
                .andExpect(jsonPath("$.data.content[0].costPriceSource").doesNotExist());

        String secret = appProperties.getInternal().getSecret();
        mockMvc.perform(get("/api/internal/products/catalogue")
                        .header("X-Internal-Secret", secret))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].sku").exists())
                .andExpect(jsonPath("$.data[0].costPrice").doesNotExist())
                .andExpect(jsonPath("$.data[0].costPriceSource").doesNotExist());
    }

    @Test
    void assistantMessageDerivesServerIdentityAndPreventsSpoofing() throws Exception {
        when(aiServiceProxy.forwardAssistantPost(eq("/assistant/message"), anyMap()))
                .thenAnswer(invocation -> {
                    @SuppressWarnings("unchecked")
                    Map<String, Object> forwarded = (Map<String, Object>) invocation.getArgument(1);
                    return objectMapper.createObjectNode()
                            .put("sessionId", "sess_test")
                            .put("reply", "Grounded response")
                            .put("intent", "PRODUCT_SEARCH")
                            .put("providerMode", "mock")
                            .put("providerModel", "gemini-2.5-flash-lite-mock")
                            .put("customerScopeSeen", String.valueOf(forwarded.get("customerScope")))
                            .put("customerIdSeen", String.valueOf(forwarded.get("customerId")));
                });

        mockMvc.perform(post("/api/ai/assistant/message")
                        .header("Authorization", "Bearer " + customerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"message\":\"Find paneer\",\"userId\":9999,\"customerId\":\"app_user:9999\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.customerIdSeen").value(org.hamcrest.Matchers.not("app_user:9999")))
                .andExpect(jsonPath("$.data.customerScopeSeen").value(org.hamcrest.Matchers.startsWith("app_user:")));
    }

    @Test
    void proposalConfirmRequiresAuthValidatesStockAndPreventsDuplicates() throws Exception {
        String payload = objectMapper.writeValueAsString(Map.of(
                "proposalId", "prop_p8_test_1",
                "items", List.of(Map.of("productId", activeProduct.getId(), "quantity", 2))
        ));

        // Unauthenticated confirm rejected
        mockMvc.perform(post("/api/ai/assistant/proposal/confirm")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isForbidden());

        // Inactive product confirm rejected cleanly
        String badPayload = objectMapper.writeValueAsString(Map.of(
                "proposalId", "prop_p8_bad",
                "items", List.of(Map.of("productId", inactiveProduct.getId(), "quantity", 1))
        ));
        mockMvc.perform(post("/api/ai/assistant/proposal/confirm")
                        .header("Authorization", "Bearer " + customerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(badPayload))
                .andExpect(status().isBadRequest());

        // Authenticated valid confirm adds exact qty 2, replay returns idempotent cart with qty 2
        mockMvc.perform(post("/api/ai/assistant/proposal/confirm")
                        .header("Authorization", "Bearer " + customerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.totalItemCount").value(2));

        mockMvc.perform(post("/api/ai/assistant/proposal/confirm")
                        .header("Authorization", "Bearer " + customerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(payload))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.totalItemCount").value(2));
    }

    @Test
    void assistantMetricsEndpointRequiresAdminRole() throws Exception {
        when(aiServiceProxy.getAssistantGet("/assistant/metrics"))
                .thenReturn(objectMapper.createObjectNode().put("totalRequests", 3));

        mockMvc.perform(get("/api/ai/assistant/metrics")
                        .header("Authorization", "Bearer " + customerToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/api/ai/assistant/metrics")
                        .header("Authorization", "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.totalRequests").value(3));
    }
}
