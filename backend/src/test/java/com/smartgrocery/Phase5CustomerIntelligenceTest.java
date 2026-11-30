package com.smartgrocery;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.smartgrocery.ai.AiServiceProxy;
import com.smartgrocery.category.CategoryRepository;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.order.OrderStatus;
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
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.math.BigDecimal;
import java.util.Map;

import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class Phase5CustomerIntelligenceTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private OrderRepository orderRepository;

    @Autowired
    private ProductExternalMappingRepository mappingRepository;

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private CategoryRepository categoryRepository;

    @Autowired
    private JwtUtils jwtUtils;

    @MockBean
    private AiServiceProxy aiServiceProxy;

    private final ObjectMapper mapper = new ObjectMapper();

    @BeforeEach
    void cleanSetup() {
        orderRepository.deleteAll();
        mappingRepository.deleteAll();
        productRepository.deleteAll();
        categoryRepository.deleteAll();
        userRepository.deleteAll();
    }

    @AfterEach
    void cleanTearDown() {
        orderRepository.deleteAll();
        mappingRepository.deleteAll();
        productRepository.deleteAll();
        categoryRepository.deleteAll();
        userRepository.deleteAll();
    }

    @Test
    void customerIntelligenceMeUsesAuthenticatedPrincipalAndExcludesCancelledFailedOrders() throws Exception {
        User shopperA = userRepository.save(User.builder()
                .name("Shopper A")
                .email("shoppera@phase5.local")
                .passwordHash("hash")
                .role("ROLE_USER")
                .build());
        User shopperB = userRepository.save(User.builder()
                .name("Shopper B")
                .email("shopperb@phase5.local")
                .passwordHash("hash")
                .role("ROLE_USER")
                .build());

        // Confirmed order for A
        orderRepository.save(Order.builder()
                .orderNumber("ORD-P5-1")
                .user(shopperA)
                .subtotal(new BigDecimal("450.00"))
                .deliveryFee(new BigDecimal("40.00"))
                .discount(BigDecimal.ZERO)
                .totalAmount(new BigDecimal("490.00"))
                .currency("INR")
                .orderStatus(OrderStatus.CONFIRMED)
                .build());
        // Cancelled order for A (must be excluded from eligible counts/spend)
        orderRepository.save(Order.builder()
                .orderNumber("ORD-P5-2")
                .user(shopperA)
                .subtotal(new BigDecimal("900.00"))
                .deliveryFee(BigDecimal.ZERO)
                .discount(BigDecimal.ZERO)
                .totalAmount(new BigDecimal("900.00"))
                .currency("INR")
                .orderStatus(OrderStatus.CANCELLED)
                .build());

        // Anonymous rejected
        mockMvc.perform(get("/api/intelligence/me"))
                .andExpect(status().is4xxClientError());

        String jwtA = jwtUtils.generateToken(shopperA.getId(), shopperA.getEmail(), shopperA.getRole());
        String jwtB = jwtUtils.generateToken(shopperB.getId(), shopperB.getEmail(), shopperB.getRole());

        mockMvc.perform(get("/api/intelligence/me")
                        .header("Authorization", "Bearer " + jwtA))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.canonicalCustomerId").value("app_user:" + shopperA.getId()))
                .andExpect(jsonPath("$.data.isSynthetic").value(false))
                .andExpect(jsonPath("$.data.historyTier").value("LIMITED_HISTORY"))
                .andExpect(jsonPath("$.data.eligibleOrdersCount").value(1))
                .andExpect(jsonPath("$.data.totalSpend").value(490.0));

        // Shopper B has zero orders -> NO_HISTORY cold-start without seeing A's orders
        mockMvc.perform(get("/api/intelligence/me")
                        .header("Authorization", "Bearer " + jwtB))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.canonicalCustomerId").value("app_user:" + shopperB.getId()))
                .andExpect(jsonPath("$.data.historyTier").value("NO_HISTORY"))
                .andExpect(jsonPath("$.data.eligibleOrdersCount").value(0));
    }

    @Test
    void adminIntelligenceEndpointsEnforceAdminRoleAndHandleAiServiceState() throws Exception {
        User shopper = userRepository.save(User.builder()
                .name("Shopper")
                .email("user@phase5admin.local")
                .passwordHash("hash")
                .role("ROLE_USER")
                .build());
        User admin = userRepository.save(User.builder()
                .name("Admin")
                .email("admin@phase5admin.local")
                .passwordHash("hash")
                .role("ROLE_ADMIN")
                .build());

        String userJwt = jwtUtils.generateToken(shopper.getId(), shopper.getEmail(), shopper.getRole());
        String adminJwt = jwtUtils.generateToken(admin.getId(), admin.getEmail(), admin.getRole());

        mockMvc.perform(get("/api/admin/intelligence/overview"))
                .andExpect(status().is4xxClientError());
        mockMvc.perform(get("/api/admin/intelligence/overview")
                        .header("Authorization", "Bearer " + userJwt))
                .andExpect(status().isForbidden());

        ObjectNode mockMeta = mapper.createObjectNode().put("total_training_customers", 954);
        ObjectNode mockSeg = mapper.createObjectNode().put("eligible_customers", 954);
        ObjectNode mockCl = mapper.createObjectNode().put("selected_k", 2);

        when(aiServiceProxy.getIntelligenceArtifact(eq("/intelligence/metadata"), anyMap())).thenReturn(mockMeta);
        when(aiServiceProxy.getIntelligenceArtifact(eq("/intelligence/segments"), anyMap())).thenReturn(mockSeg);
        when(aiServiceProxy.getIntelligenceArtifact(eq("/intelligence/clusters"), anyMap())).thenReturn(mockCl);

        mockMvc.perform(get("/api/admin/intelligence/overview")
                        .header("Authorization", "Bearer " + adminJwt))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.available").value(true))
                .andExpect(jsonPath("$.data.metadata.total_training_customers").value(954))
                .andExpect(jsonPath("$.data.clusters.selected_k").value(2));

        // Graceful handling when AI service unavailable
        when(aiServiceProxy.getIntelligenceArtifact(eq("/intelligence/temporal-summary"), anyMap())).thenReturn(null);
        mockMvc.perform(get("/api/admin/intelligence/temporal")
                        .header("Authorization", "Bearer " + adminJwt))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.available").value(false));
    }
}
