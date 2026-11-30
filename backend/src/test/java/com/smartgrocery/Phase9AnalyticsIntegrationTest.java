package com.smartgrocery;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.smartgrocery.ai.AiServiceProxy;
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
import org.springframework.http.ResponseEntity;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.util.Map;

import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@Transactional
class Phase9AnalyticsIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private JwtUtils jwtUtils;

    @MockBean
    private AiServiceProxy aiServiceProxy;

    private String customerToken;
    private String adminToken;

    @BeforeEach
    void setupUsers() {
        User customer = userRepository.save(User.builder()
                .name("Phase9 Customer")
                .email("p9_user_" + System.nanoTime() + "@basketiq.in")
                .passwordHash("encoded_pw")
                .role("ROLE_USER")
                .build());

        User admin = userRepository.save(User.builder()
                .name("Phase9 Admin")
                .email("p9_admin_" + System.nanoTime() + "@basketiq.in")
                .passwordHash("encoded_pw")
                .role("ROLE_ADMIN")
                .build());

        customerToken = jwtUtils.generateToken(customer.getId(), customer.getEmail(), customer.getRole());
        adminToken = jwtUtils.generateToken(admin.getId(), admin.getEmail(), admin.getRole());
    }

    @Test
    void unauthenticatedAndCustomerRejectedFromAdminAnalyticsEndpoints() throws Exception {
        mockMvc.perform(get("/api/admin/analytics/overview"))
                .andExpect(status().is4xxClientError());

        mockMvc.perform(get("/api/admin/analytics/overview")
                        .header("Authorization", "Bearer " + customerToken))
                .andExpect(status().isForbidden());

        mockMvc.perform(get("/api/admin/analytics/export?type=rules_csv")
                        .header("Authorization", "Bearer " + customerToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void adminCanAccessResearchOverviewAndSimulation() throws Exception {
        JsonNode overviewPayload = objectMapper.readTree("{\"datasetId\":\"basketiq_synthetic\",\"counts\":{\"cleanTransactions\":9525}}");
        when(aiServiceProxy.getAnalyticsGet(eq("/analytics/overview"), anyMap())).thenReturn(overviewPayload);

        mockMvc.perform(get("/api/admin/analytics/overview?datasetId=basketiq_synthetic")
                        .header("Authorization", "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.datasetId").value("basketiq_synthetic"))
                .andExpect(jsonPath("$.counts.cleanTransactions").value(9525));

        JsonNode simPayload = objectMapper.readTree("{\"datasetId\":\"basketiq_synthetic\",\"enhancedRecommendations\":[{\"sku\":\"BIQ-018\"}]}");
        when(aiServiceProxy.forwardAnalyticsPost(eq("/analytics/bvs-lab/simulate"), anyMap())).thenReturn(simPayload);

        mockMvc.perform(post("/api/admin/analytics/bvs-lab/simulate")
                        .header("Authorization", "Bearer " + adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(Map.of(
                                "datasetId", "basketiq_synthetic",
                                "basketItems", java.util.List.of("BIQ-001"),
                                "weightProfile", "balanced"
                        ))))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.enhancedRecommendations[0].sku").value("BIQ-018"));
    }

    @Test
    void adminExportStreamsAttachmentHeadersAndHandlesUpstreamUnavailableGracefully() throws Exception {
        byte[] csvBytes = "RuleID,Support\nR1,0.0162\n".getBytes(StandardCharsets.UTF_8);
        when(aiServiceProxy.getAnalyticsExport("rules_csv", "basketiq_synthetic"))
                .thenReturn(ResponseEntity.ok().contentType(MediaType.parseMediaType("text/csv")).body(csvBytes));

        mockMvc.perform(get("/api/admin/analytics/export?type=rules_csv&datasetId=basketiq_synthetic")
                        .header("Authorization", "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(header().string("Content-Disposition", org.hamcrest.Matchers.containsString("basketiq_basketiq_synthetic_rules.csv")))
                .andExpect(content().string(org.hamcrest.Matchers.containsString("R1,0.0162")));

        when(aiServiceProxy.getAnalyticsGet(anyString(), anyMap())).thenReturn(null);
        mockMvc.perform(get("/api/admin/analytics/research-evaluation")
                        .header("Authorization", "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.available").value(false));
    }

    @Test
    void adminCanAccessExternalUciDatasetAndCrossDatasetCsvExport() throws Exception {
        JsonNode uciOverview = objectMapper.readTree(
                "{\"datasetId\":\"uci_online_retail_ii\",\"isSynthetic\":false,\"currency\":\"GBP\",\"counts\":{\"cleanTransactions\":39516}}"
        );
        when(aiServiceProxy.getAnalyticsGet(eq("/analytics/overview"), anyMap())).thenReturn(uciOverview);

        mockMvc.perform(get("/api/admin/analytics/overview?datasetId=uci_online_retail_ii")
                        .header("Authorization", "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.datasetId").value("uci_online_retail_ii"))
                .andExpect(jsonPath("$.isSynthetic").value(false))
                .andExpect(jsonPath("$.currency").value("GBP"))
                .andExpect(jsonPath("$.counts.cleanTransactions").value(39516));

        byte[] crossCsv = "DatasetKey,DatasetRole,Currency\nuci_online_retail_ii,REAL-WORLD PUBLIC DATASET,GBP\n"
                .getBytes(StandardCharsets.UTF_8);
        when(aiServiceProxy.getAnalyticsExport("cross_dataset_csv", "uci_online_retail_ii"))
                .thenReturn(ResponseEntity.ok().contentType(MediaType.parseMediaType("text/csv")).body(crossCsv));

        mockMvc.perform(get("/api/admin/analytics/export?type=cross_dataset_csv&datasetId=uci_online_retail_ii")
                        .header("Authorization", "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(header().string("Content-Disposition", org.hamcrest.Matchers.containsString("cross_dataset.csv")))
                .andExpect(content().string(org.hamcrest.Matchers.containsString("REAL-WORLD PUBLIC DATASET")));
    }

    @Test
    void customerRejectedFromUciDatasetAndInvalidDatasetNormalizedSafely() throws Exception {
        mockMvc.perform(get("/api/admin/analytics/overview?datasetId=uci_online_retail_ii")
                        .header("Authorization", "Bearer " + customerToken))
                .andExpect(status().isForbidden());

        JsonNode fallbackOverview = objectMapper.readTree("{\"datasetId\":\"basketiq_synthetic\"}");
        when(aiServiceProxy.getAnalyticsGet(eq("/analytics/overview"), anyMap())).thenReturn(fallbackOverview);

        mockMvc.perform(get("/api/admin/analytics/overview?datasetId=../../etc/passwd")
                        .header("Authorization", "Bearer " + adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.datasetId").value("basketiq_synthetic"));
    }
}
