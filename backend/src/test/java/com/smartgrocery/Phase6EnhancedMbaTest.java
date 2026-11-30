package com.smartgrocery;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.smartgrocery.ai.AiServiceProxy;
import com.smartgrocery.cart.CartItemRepository;
import com.smartgrocery.cart.CartRepository;
import com.smartgrocery.category.Category;
import com.smartgrocery.category.CategoryRepository;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductExternalMappingRepository;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.security.JwtUtils;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

import static org.hamcrest.Matchers.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class Phase6EnhancedMbaTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private ProductExternalMappingRepository mappingRepository;

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private CategoryRepository categoryRepository;

    @Autowired
    private CartItemRepository cartItemRepository;

    @Autowired
    private CartRepository cartRepository;

    @Autowired
    private JwtUtils jwtUtils;

    @MockBean
    private AiServiceProxy aiServiceProxy;

    private final ObjectMapper mapper = new ObjectMapper();
    private Product anchorProduct;
    private Product targetProduct;
    private User regularUser;
    private User adminUser;

    @BeforeEach
    void cleanSetup() {
        cartItemRepository.deleteAll();
        cartRepository.deleteAll();
        mappingRepository.deleteAll();
        productRepository.deleteAll();
        categoryRepository.deleteAll();
        userRepository.deleteAll();

        Category cat = categoryRepository.save(Category.builder()
                .name("Staples & Essentials")
                .slug("staples-essentials")
                .displayOrder(1)
                .active(true)
                .build());

        anchorProduct = productRepository.save(Product.builder()
                .sku("BIQ-001")
                .name("Royal Basmati Rice 1 kg")
                .slug("royal-basmati-rice-biq-001")
                .category(cat)
                .price(new BigDecimal("149.00"))
                .costPrice(new BigDecimal("110.00"))
                .costPriceSource("SYNTHETIC_DEMO")
                .unit("1 kg")
                .stockQuantity(50)
                .provenance("BASKETIQ_DEMO")
                .active(true)
                .build());

        targetProduct = productRepository.save(Product.builder()
                .sku("BIQ-127")
                .name("Classic Garam Masala 100g")
                .slug("classic-garam-masala-biq-127")
                .category(cat)
                .price(new BigDecimal("95.00"))
                .costPrice(new BigDecimal("62.00"))
                .costPriceSource("SYNTHETIC_DEMO")
                .unit("100 g")
                .stockQuantity(60)
                .provenance("BASKETIQ_DEMO")
                .active(true)
                .build());

        regularUser = userRepository.save(User.builder()
                .name("Test Shopper")
                .email("shopper6@basketiq.local")
                .passwordHash("hashed")
                .role("ROLE_USER")
                .build());

        adminUser = userRepository.save(User.builder()
                .name("Test Admin")
                .email("admin6@basketiq.local")
                .passwordHash("hashed")
                .role("ROLE_ADMIN")
                .build());
    }

    @AfterEach
    void tearDown() {
        cartItemRepository.deleteAll();
        cartRepository.deleteAll();
        mappingRepository.deleteAll();
        productRepository.deleteAll();
        categoryRepository.deleteAll();
        userRepository.deleteAll();
    }

    private ObjectNode mockEnhancedRecommendPayload() {
        ObjectNode root = mapper.createObjectNode();
        root.put("datasetId", "basketiq_synthetic");
        root.put("modeUsed", "cold_start_contextual");
        root.put("historyTier", "NO_HISTORY");
        ArrayNode recs = mapper.createArrayNode();
        ObjectNode item = mapper.createObjectNode();
        item.put("canonicalProductId", "basketiq:BIQ-127");
        item.put("sku", "BIQ-127");
        item.put("productName", "Classic Garam Masala 100g");
        item.put("ruleId", "RULE-FPG-MOCK");
        item.put("datasetId", "basketiq_synthetic");
        item.put("isSynthetic", true);
        item.put("mode", "cold_start_contextual");
        item.put("isAssociationRule", true);
        item.put("metricsAvailable", true);
        item.put("support", 0.025);
        item.put("confidence", 0.42);
        item.put("lift", 2.35);
        item.put("combinedSupportCount", 190);
        item.put("totalTrainingTransactions", 7620);
        item.put("supportingRuleCount", 1);
        item.put("traditionalRank", 2);
        item.put("enhancedRank", 1);
        item.put("businessValueScore", 0.61);
        item.put("businessValueScore100", 61.0);
        item.put("score", 0.61);
        item.put("weightProfile", "balanced");
        item.put("evidenceCoverage", 0.75);
        item.put("personalizedHistoryUsed", false);
        item.put("historyTier", "NO_HISTORY");
        ArrayNode tags = mapper.createArrayNode().add("Frequently paired").add("Evening contextual fit");
        item.set("explanationTags", tags);
        item.put("reason", "Frequently bought with Royal Basmati Rice and seasonally aligned.");
        recs.add(item);
        root.set("recommendations", recs);
        return root;
    }

    @Test
    void publicProductAndCartRecommendationsExcludeWholesaleCostAndDeriveJwtIdentitySafely() throws Exception {
        when(aiServiceProxy.forwardEnhancedMbaPost(eq("/enhanced-mba/recommend"), anyMap()))
                .thenReturn(mockEnhancedRecommendPayload());

        // Anonymous request (even if client tries passing spoofed customerId param, must ignore & pass customerId=null)
        mockMvc.perform(get("/api/recommendations/products/{id}", anchorProduct.getId())
                        .param("customerId", "app_user:999"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data[0].product.sku").value("BIQ-127"))
                .andExpect(jsonPath("$.data[0].product.costPrice").doesNotExist())
                .andExpect(jsonPath("$.data[0].product.costPriceSource").doesNotExist())
                .andExpect(jsonPath("$.data[0].adminBreakdown").doesNotExist())
                .andExpect(jsonPath("$.data[0].explanationTags", hasItem("Frequently paired")));

        ArgumentCaptor<Map<String, Object>> captor = ArgumentCaptor.forClass(Map.class);
        verify(aiServiceProxy).forwardEnhancedMbaPost(eq("/enhanced-mba/recommend"), captor.capture());
        assertNull(captor.getValue().get("customerId"));
        assertEquals(false, captor.getValue().get("includeAdminBreakdown"));

        // Authenticated USER cart recommendation must derive customerId strictly from JWT principal
        String userToken = jwtUtils.generateToken(regularUser.getId(), regularUser.getEmail(), regularUser.getRole());
        mockMvc.perform(post("/api/recommendations/cart")
                        .header("Authorization", "Bearer " + userToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"cartProductIds\":[" + anchorProduct.getId() + "],\"limit\":4}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].product.costPrice").doesNotExist());

        ArgumentCaptor<Map<String, Object>> authCaptor = ArgumentCaptor.forClass(Map.class);
        verify(aiServiceProxy, org.mockito.Mockito.times(2))
                .forwardEnhancedMbaPost(eq("/enhanced-mba/recommend"), authCaptor.capture());
        assertEquals("app_user:" + regularUser.getId(), authCaptor.getAllValues().get(1).get("customerId"));
    }

    @Test
    void personalizedEndpointRequiresAuthenticationAndScopesToPrincipal() throws Exception {
        mockMvc.perform(get("/api/recommendations/personalized"))
                .andExpect(status().is4xxClientError());

        when(aiServiceProxy.forwardEnhancedMbaPost(eq("/enhanced-mba/recommend"), anyMap()))
                .thenReturn(mockEnhancedRecommendPayload());

        String userToken = jwtUtils.generateToken(regularUser.getId(), regularUser.getEmail(), regularUser.getRole());
        mockMvc.perform(get("/api/recommendations/personalized")
                        .header("Authorization", "Bearer " + userToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.canonicalCustomerId").value("app_user:" + regularUser.getId()));
    }

    @Test
    void adminEnhancedMbaEndpointsEnforceRoleAdminAndProxyCleanly() throws Exception {
        String userToken = jwtUtils.generateToken(regularUser.getId(), regularUser.getEmail(), regularUser.getRole());
        String adminToken = jwtUtils.generateToken(adminUser.getId(), adminUser.getEmail(), adminUser.getRole());

        mockMvc.perform(get("/api/admin/enhanced-mba/configurations"))
                .andExpect(status().isForbidden());
        mockMvc.perform(get("/api/admin/enhanced-mba/configurations")
                        .header("Authorization", "Bearer " + userToken))
                .andExpect(status().isForbidden());

        ObjectNode mockCfg = mapper.createObjectNode().putObject("weightProfiles").put("balanced", "ok");
        when(aiServiceProxy.getEnhancedMbaGet(eq("/enhanced-mba/configurations"), eq(null)))
                .thenReturn(mockCfg);
        mockMvc.perform(get("/api/admin/enhanced-mba/configurations")
                        .header("Authorization", "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.available").value(true));

        ObjectNode mockComp = mapper.createObjectNode().put("datasetId", "basketiq_synthetic");
        when(aiServiceProxy.forwardEnhancedMbaPost(eq("/enhanced-mba/compare"), anyMap()))
                .thenReturn(mockComp);
        mockMvc.perform(post("/api/admin/enhanced-mba/compare")
                        .header("Authorization", "Bearer " + adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"datasetId\":\"basketiq_synthetic\",\"basketItems\":[\"BIQ-001\"]}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.available").value(true))
                .andExpect(jsonPath("$.data.comparison.datasetId").value("basketiq_synthetic"));
    }

    @Test
    void authMeReturnsUnauthorizedInsteadOfServerErrorWhenAnonymous() throws Exception {
        mockMvc.perform(get("/api/auth/me"))
                .andExpect(status().isUnauthorized());
    }
}
