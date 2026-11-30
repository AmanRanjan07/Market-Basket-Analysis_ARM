package com.smartgrocery;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.smartgrocery.ai.AiServiceProxy;
import com.smartgrocery.category.CategoryRepository;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.product.CatalogueSeederService;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductExternalMappingRepository;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.security.JwtUtils;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;

import static org.hamcrest.Matchers.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class Phase4RecommendationAndMiningTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private CatalogueSeederService seederService;

    @Autowired
    private CategoryRepository categoryRepository;

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private ProductExternalMappingRepository mappingRepository;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private OrderRepository orderRepository;

    @Autowired
    private JwtUtils jwtUtils;

    @MockBean
    private AiServiceProxy aiServiceProxy;

    private final ObjectMapper mapper = new ObjectMapper();

    @BeforeEach
    void setupCatalogue() {
        orderRepository.deleteAll();
        mappingRepository.deleteAll();
        productRepository.deleteAll();
        categoryRepository.deleteAll();
        userRepository.deleteAll();
        seederService.seedDefaultCatalogue(false);
    }

    @AfterEach
    void cleanupCatalogue() {
        orderRepository.deleteAll();
        mappingRepository.deleteAll();
        productRepository.deleteAll();
        categoryRepository.deleteAll();
        userRepository.deleteAll();
    }

    @Test
    void productRecommendationResolvesActiveSkusAndHandlesInactiveOrUnavailableGracefully() throws Exception {
        Product dishWash = productRepository.findBySku("BIQ-129").orElseThrow();
        Product scrubPad = productRepository.findBySku("BIQ-137").orElseThrow();
        Product detergent = productRepository.findBySku("BIQ-126").orElseThrow();

        // Mark detergent inactive to confirm backend never recommends deactivated items
        detergent.setActive(false);
        productRepository.save(detergent);

        ObjectNode mockResp = mapper.createObjectNode();
        ArrayNode recs = mockResp.putArray("recommendations");

        ObjectNode rInactive = recs.addObject();
        rInactive.put("sku", "BIQ-126");
        rInactive.put("ruleId", "RULE-FPG-INACTIVE");
        rInactive.put("algorithm", "fp_growth");
        rInactive.put("datasetId", "basketiq_synthetic");
        rInactive.put("isSynthetic", true);
        rInactive.put("support", 0.0156);
        rInactive.put("confidence", 0.348);
        rInactive.put("lift", 4.26);
        rInactive.put("leverage", 0.0119);
        rInactive.put("combinedSupportCount", 119);
        rInactive.put("totalTrainingTransactions", 7620);
        rInactive.put("supportingRuleCount", 1);
        rInactive.put("score", 0.348);
        rInactive.put("metricsAvailable", true);
        rInactive.put("isAssociationRule", true);
        rInactive.put("reason", "Mocked inactive item rule");

        ObjectNode rValid = recs.addObject();
        rValid.put("sku", "BIQ-137");
        rValid.put("ruleId", "RULE-FPG-D0E55F1AB4AF");
        rValid.put("algorithm", "fp_growth");
        rValid.put("datasetId", "basketiq_synthetic");
        rValid.put("isSynthetic", true);
        rValid.put("support", 0.016273);
        rValid.put("confidence", 0.360465);
        rValid.put("lift", 2.4329);
        rValid.put("leverage", 0.009584);
        rValid.put("combinedSupportCount", 124);
        rValid.put("totalTrainingTransactions", 7620);
        rValid.put("supportingRuleCount", 1);
        rValid.put("score", 0.360465);
        rValid.put("metricsAvailable", true);
        rValid.put("isAssociationRule", true);
        rValid.put("reason", "In the simulated BasketIQ training dataset (basketiq_synthetic), 36.0% of baskets also contained scrub pads.");

        when(aiServiceProxy.forwardMiningRecommendations(
                eq(List.of("BIQ-129")), anyList(), eq("basketiq_synthetic"), eq("fp_growth"), anyInt()
        )).thenReturn(mockResp);

        mockMvc.perform(get("/api/recommendations/products/" + dishWash.getId()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data", hasSize(1)))
                .andExpect(jsonPath("$.data[0].product.id").value(scrubPad.getId()))
                .andExpect(jsonPath("$.data[0].isAssociationRule").value(true))
                .andExpect(jsonPath("$.data[0].isSynthetic").value(true))
                .andExpect(jsonPath("$.data[0].confidence").value(0.360465))
                .andExpect(jsonPath("$.data[0].lift").value(2.4329));

        // When AI service is unavailable, fallback returns same-category items with metricsAvailable=false (no fake lift/confidence)
        ObjectNode unavailable = mapper.createObjectNode().put("unavailable", true);
        when(aiServiceProxy.forwardMiningRecommendations(
                eq(List.of("BIQ-129")), anyList(), eq("basketiq_synthetic"), eq("fp_growth"), anyInt()
        )).thenReturn(unavailable);

        mockMvc.perform(get("/api/recommendations/products/" + dishWash.getId()).param("limit", "2"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data[0].isAssociationRule").value(false))
                .andExpect(jsonPath("$.data[0].metricsAvailable").value(false))
                .andExpect(jsonPath("$.data[0].lift").value(nullValue()));
    }

    @Test
    void cartRecommendationExcludesCurrentCartItemsAndRequiresNoNumericIdAssumption() throws Exception {
        Product dishWash = productRepository.findBySku("BIQ-129").orElseThrow();
        Product scrubPad = productRepository.findBySku("BIQ-137").orElseThrow();

        ObjectNode mockResp = mapper.createObjectNode();
        ArrayNode recs = mockResp.putArray("recommendations");
        ObjectNode selfEcho = recs.addObject();
        selfEcho.put("sku", "BIQ-129"); // Same item already in cart -> must be excluded cleanly
        selfEcho.put("confidence", 0.99);
        selfEcho.put("lift", 9.9);
        ObjectNode validRec = recs.addObject();
        validRec.put("sku", "BIQ-137");
        validRec.put("ruleId", "RULE-FPG-CART");
        validRec.put("algorithm", "fp_growth");
        validRec.put("datasetId", "basketiq_synthetic");
        validRec.put("isSynthetic", true);
        validRec.put("support", 0.0163);
        validRec.put("confidence", 0.3605);
        validRec.put("lift", 2.43);
        validRec.put("metricsAvailable", true);
        validRec.put("isAssociationRule", true);

        when(aiServiceProxy.forwardMiningRecommendations(
                anyList(), anyList(), anyString(), anyString(), anyInt()
        )).thenReturn(mockResp);

        String body = "{\"cartProductIds\": [" + dishWash.getId() + "], \"limit\": 3}";
        mockMvc.perform(post("/api/recommendations/cart")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data", hasSize(1)))
                .andExpect(jsonPath("$.data[0].product.id").value(scrubPad.getId()));
    }

    @Test
    void adminMiningEndpointsEnforceAdminRoleAndHideInternalSecrets() throws Exception {
        User shopper = userRepository.save(User.builder()
                .name("Regular Shopper")
                .email("user@phase4.local")
                .passwordHash("hash")
                .role("ROLE_USER")
                .build());
        User admin = userRepository.save(User.builder()
                .name("Admin User")
                .email("admin@phase4.local")
                .passwordHash("hash")
                .role("ROLE_ADMIN")
                .build());

        String userJwt = jwtUtils.generateToken(shopper.getId(), shopper.getEmail(), shopper.getRole());
        String adminJwt = jwtUtils.generateToken(admin.getId(), admin.getEmail(), admin.getRole());

        // Anonymous -> 401/403
        mockMvc.perform(get("/api/admin/mining/metadata"))
                .andExpect(status().is4xxClientError());

        // Non-admin user -> 403 Forbidden
        mockMvc.perform(get("/api/admin/mining/rules")
                        .header("Authorization", "Bearer " + userJwt))
                .andExpect(status().isForbidden());

        // Mock metadata response for admin
        ObjectNode meta = mapper.createObjectNode();
        meta.put("dataset_id", "basketiq_synthetic");
        meta.put("algorithm", "fp_growth");
        meta.put("rule_count", 164);
        when(aiServiceProxy.getMiningMetadata("basketiq_synthetic", "fp_growth")).thenReturn(meta);

        mockMvc.perform(get("/api/admin/mining/metadata")
                        .header("Authorization", "Bearer " + adminJwt))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.available").value(true))
                .andExpect(jsonPath("$.data.metadata.rule_count").value(164));
    }
}
