package com.smartgrocery.ai;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.smartgrocery.config.AppProperties;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.util.UriComponentsBuilder;

import java.util.List;
import java.util.Map;

@Slf4j
@Service
@RequiredArgsConstructor
public class AiServiceProxy {

    private final AppProperties appProperties;
    private final RestTemplate restTemplate = new RestTemplate();
    private final ObjectMapper objectMapper = new ObjectMapper();

    private HttpHeaders createHeaders() {
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        String secret = appProperties.getInternal().getSecret();
        if (secret != null && !secret.isBlank()) {
            headers.set("X-Internal-Secret", secret.trim());
        }
        return headers;
    }

    public JsonNode forwardChat(Map<String, Object> payload) {
        String url = appProperties.getAiService().getUrl() + "/chat";
        try {
            HttpEntity<Map<String, Object>> request = new HttpEntity<>(payload, createHeaders());
            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.error("Failed to communicate with Python AI Chat Service: {}", e.getMessage());
            // Graceful fallback response
            return objectMapper.createObjectNode()
                    .put("success", true)
                    .put("reply", "I'm having trouble connecting to the AI Assistant right now. You can still search for products in the catalogue or try again shortly.")
                    .put("isFallback", true);
        }
    }

    public JsonNode forwardMealPlan(Map<String, Object> payload) {
        String url = appProperties.getAiService().getUrl() + "/meal-to-cart/plan";
        try {
            HttpEntity<Map<String, Object>> request = new HttpEntity<>(payload, createHeaders());
            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.error("Failed to communicate with Python AI Meal Planner Service: {}", e.getMessage());
            throw new IllegalStateException("AI Meal Planner service is currently unavailable. Please try again shortly.");
        }
    }

    public JsonNode forwardProductRecommendations(Long productId, int limit) {
        String url = appProperties.getAiService().getUrl() + "/recommendations/product?product_id=" + productId + "&limit=" + limit;
        try {
            HttpEntity<Void> request = new HttpEntity<>(createHeaders());
            ResponseEntity<String> response = restTemplate.exchange(url, HttpMethod.GET, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Recommendation service unavailable for product {}: {}", productId, e.getMessage());
            return objectMapper.createArrayNode();
        }
    }

    public JsonNode forwardCartRecommendations(Map<String, Object> payload) {
        String url = appProperties.getAiService().getUrl() + "/recommendations/cart";
        try {
            HttpEntity<Map<String, Object>> request = new HttpEntity<>(payload, createHeaders());
            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Recommendation service unavailable for cart: {}", e.getMessage());
            return objectMapper.createArrayNode();
        }
    }

    public JsonNode forwardMiningRecommendations(
            List<String> basketSkus,
            List<String> activeSkus,
            String datasetId,
            String algorithm,
            int limit
    ) {
        String url = appProperties.getAiService().getUrl() + "/mining/recommendations";
        try {
            Map<String, Object> payload = Map.of(
                    "basketSkus", basketSkus,
                    "activeSkus", activeSkus != null ? activeSkus : List.of(),
                    "datasetId", datasetId != null ? datasetId : "basketiq_synthetic",
                    "algorithm", algorithm != null ? algorithm : "fp_growth",
                    "limit", Math.max(1, Math.min(limit, 20))
            );
            HttpEntity<Map<String, Object>> request = new HttpEntity<>(payload, createHeaders());
            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Mining recommendation service unavailable: {}", e.getMessage());
            return objectMapper.createObjectNode().put("unavailable", true);
        }
    }

    public JsonNode getMiningMetadata(String datasetId, String algorithm) {
        String url = UriComponentsBuilder
                .fromHttpUrl(appProperties.getAiService().getUrl() + "/mining/metadata")
                .queryParam("dataset_id", datasetId != null ? datasetId : "basketiq_synthetic")
                .queryParam("algorithm", algorithm != null ? algorithm : "fp_growth")
                .toUriString();
        try {
            HttpEntity<Void> request = new HttpEntity<>(createHeaders());
            ResponseEntity<String> response = restTemplate.exchange(url, HttpMethod.GET, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Mining metadata unavailable: {}", e.getMessage());
            return null;
        }
    }

    public JsonNode getMiningRules(
            String datasetId,
            String algorithm,
            String sortBy,
            String search,
            int page,
            int pageSize
    ) {
        UriComponentsBuilder builder = UriComponentsBuilder
                .fromHttpUrl(appProperties.getAiService().getUrl() + "/mining/rules")
                .queryParam("dataset_id", datasetId != null ? datasetId : "basketiq_synthetic")
                .queryParam("algorithm", algorithm != null ? algorithm : "fp_growth")
                .queryParam("sort_by", sortBy != null ? sortBy : "confidence")
                .queryParam("page", page)
                .queryParam("page_size", pageSize);
        if (search != null && !search.isBlank()) {
            builder.queryParam("search", search.trim());
        }
        try {
            HttpEntity<Void> request = new HttpEntity<>(createHeaders());
            ResponseEntity<String> response = restTemplate.exchange(builder.toUriString(), HttpMethod.GET, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Mining rules endpoint unavailable: {}", e.getMessage());
            return null;
        }
    }

    public JsonNode getIntelligenceArtifact(String path, Map<String, Object> queryParams) {
        UriComponentsBuilder builder = UriComponentsBuilder
                .fromHttpUrl(appProperties.getAiService().getUrl() + path);
        if (queryParams != null) {
            for (Map.Entry<String, Object> entry : queryParams.entrySet()) {
                if (entry.getValue() != null && !entry.getValue().toString().isBlank()) {
                    builder.queryParam(entry.getKey(), entry.getValue().toString());
                }
            }
        }
        try {
            HttpEntity<Void> request = new HttpEntity<>(createHeaders());
            ResponseEntity<String> response = restTemplate.exchange(builder.toUriString(), HttpMethod.GET, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Customer intelligence endpoint {} unavailable: {}", path, e.getMessage());
            return null;
        }
    }

    // --- Phase 6: Enhanced MBA & BVS Proxy Methods ---

    public JsonNode forwardEnhancedMbaPost(String path, Map<String, Object> body) {
        String url = appProperties.getAiService().getUrl() + path;
        try {
            HttpEntity<Map<String, Object>> request = new HttpEntity<>(body, createHeaders());
            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Enhanced MBA POST {} unavailable: {}", path, e.getMessage());
            return null;
        }
    }

    public JsonNode getEnhancedMbaGet(String path, Map<String, Object> queryParams) {
        UriComponentsBuilder builder = UriComponentsBuilder.fromHttpUrl(appProperties.getAiService().getUrl() + path);
        if (queryParams != null) {
            queryParams.forEach((k, v) -> {
                if (v != null) {
                    builder.queryParam(k, v);
                }
            });
        }
        try {
            HttpEntity<Void> request = new HttpEntity<>(createHeaders());
            ResponseEntity<String> response = restTemplate.exchange(builder.toUriString(), HttpMethod.GET, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Enhanced MBA GET {} unavailable: {}", path, e.getMessage());
            return null;
        }
    }

    // --- Phase 8: Grounded Assistant Proxy Methods ---

    public JsonNode forwardAssistantPost(String path, Map<String, Object> payload) {
        String url = appProperties.getAiService().getUrl() + path;
        try {
            HttpEntity<Map<String, Object>> request = new HttpEntity<>(payload, createHeaders());
            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.error("Phase 8 Assistant POST {} unavailable: {}", path, e.getMessage());
            return objectMapper.createObjectNode()
                    .put("sessionId", "offline_fallback")
                    .put("reply", "I am temporarily unable to reach the BasketIQ AI engine. You can browse active products directly or retry in a moment.")
                    .put("intent", "GREETING_CAPABILITIES")
                    .put("providerMode", "offline")
                    .put("providerModel", "spring-fallback")
                    .put("isFallback", true)
                    .put("fallbackReason", "AI microservice temporarily unavailable");
        }
    }

    public JsonNode getAssistantGet(String path) {
        String url = appProperties.getAiService().getUrl() + path;
        try {
            HttpEntity<Void> request = new HttpEntity<>(createHeaders());
            ResponseEntity<String> response = restTemplate.exchange(url, HttpMethod.GET, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Phase 8 Assistant GET {} unavailable: {}", path, e.getMessage());
            return null;
        }
    }

    // --- Phase 9: Retail Intelligence Dashboard & Research Laboratory ---

    public JsonNode getAnalyticsGet(String path, Map<String, Object> queryParams) {
        UriComponentsBuilder builder = UriComponentsBuilder.fromHttpUrl(appProperties.getAiService().getUrl() + path);
        if (queryParams != null) {
            for (Map.Entry<String, Object> entry : queryParams.entrySet()) {
                if (entry.getValue() != null) {
                    builder.queryParam(entry.getKey(), entry.getValue());
                }
            }
        }
        try {
            HttpEntity<Void> request = new HttpEntity<>(createHeaders());
            ResponseEntity<String> response = restTemplate.exchange(builder.toUriString(), HttpMethod.GET, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Phase 9 Analytics GET {} unavailable: {}", path, e.getMessage());
            return null;
        }
    }

    public JsonNode forwardAnalyticsPost(String path, Map<String, Object> payload) {
        String url = appProperties.getAiService().getUrl() + path;
        try {
            HttpEntity<Map<String, Object>> request = new HttpEntity<>(payload, createHeaders());
            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (Exception e) {
            log.warn("Phase 9 Analytics POST {} unavailable: {}", path, e.getMessage());
            return null;
        }
    }

    public ResponseEntity<byte[]> getAnalyticsExport(String type, String datasetId) {
        UriComponentsBuilder builder = UriComponentsBuilder
                .fromHttpUrl(appProperties.getAiService().getUrl() + "/analytics/export")
                .queryParam("type", type)
                .queryParam("datasetId", datasetId);
        try {
            HttpEntity<Void> request = new HttpEntity<>(createHeaders());
            return restTemplate.exchange(builder.toUriString(), HttpMethod.GET, request, byte[].class);
        } catch (Exception e) {
            log.warn("Phase 9 Analytics Export {} unavailable: {}", type, e.getMessage());
            return null;
        }
    }

    // --- Phase 14.2: Interactive MBA Research Lab ---

    public ResponseEntity<byte[]> getResearchLabBinary(String path, Map<String, Object> queryParams) {
        UriComponentsBuilder builder = UriComponentsBuilder.fromHttpUrl(appProperties.getAiService().getUrl() + path);
        if (queryParams != null) {
            for (Map.Entry<String, Object> entry : queryParams.entrySet()) {
                if (entry.getValue() != null) {
                    builder.queryParam(entry.getKey(), entry.getValue());
                }
            }
        }
        try {
            HttpEntity<Void> request = new HttpEntity<>(createHeaders());
            return restTemplate.exchange(builder.toUriString(), HttpMethod.GET, request, byte[].class);
        } catch (Exception e) {
            log.warn("Research Lab binary GET {} failed: {}", path, e.getMessage());
            return null;
        }
    }

    public JsonNode forwardResearchLabMultipart(
            String path,
            Map<String, String> formFields,
            byte[] fileBytes,
            String originalFilename) {
        String url = appProperties.getAiService().getUrl() + path;
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.MULTIPART_FORM_DATA);
        String secret = appProperties.getInternal().getSecret();
        if (secret != null && !secret.isBlank()) {
            headers.set("X-Internal-Secret", secret.trim());
        }

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        if (formFields != null) {
            for (Map.Entry<String, String> entry : formFields.entrySet()) {
                if (entry.getValue() != null) {
                    body.add(entry.getKey(), entry.getValue());
                }
            }
        }
        if (fileBytes != null) {
            String safeName = (originalFilename != null && !originalFilename.isBlank())
                    ? originalFilename
                    : "uploaded.csv";
            ByteArrayResource resource = new ByteArrayResource(fileBytes) {
                @Override
                public String getFilename() {
                    return safeName;
                }
            };
            body.add("file", resource);
        }

        try {
            HttpEntity<MultiValueMap<String, Object>> request = new HttpEntity<>(body, headers);
            ResponseEntity<String> response = restTemplate.postForEntity(url, request, String.class);
            return objectMapper.readTree(response.getBody());
        } catch (HttpStatusCodeException e) {
            log.warn("Research Lab multipart POST {} returned {}: {}", path, e.getStatusCode(), e.getResponseBodyAsString());
            try {
                return objectMapper.readTree(e.getResponseBodyAsString());
            } catch (Exception ignored) {
                throw new IllegalArgumentException("Research Lab request rejected: " + e.getStatusCode());
            }
        } catch (Exception e) {
            log.warn("Research Lab multipart POST {} unavailable: {}", path, e.getMessage());
            return null;
        }
    }
}
