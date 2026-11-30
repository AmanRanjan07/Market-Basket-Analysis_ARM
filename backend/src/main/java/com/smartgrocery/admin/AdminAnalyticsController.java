package com.smartgrocery.admin;

import com.fasterxml.jackson.databind.JsonNode;
import com.smartgrocery.ai.AiServiceProxy;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;

/**
 * Admin-only Phase 9 Retail Intelligence & Scientific Research Analytics Controller.
 * Reads pre-computed artifacts and interactive BVS simulations via AiServiceProxy;
 * never modifies historical transaction files or frozen held-out test metrics.
 */
@RestController
@RequestMapping("/api/admin/analytics")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class AdminAnalyticsController {

    private static final Set<String> ALLOWED_DATASETS = Set.of("basketiq_synthetic", "legacy_instacart", "uci_online_retail_ii");
    private static final Set<String> ALLOWED_ALGORITHMS = Set.of("fp_growth", "fpgrowth", "eclat");
    private static final Set<String> ALLOWED_EXPORT_TYPES = Set.of(
            "rules_csv",
            "itemsets_csv",
            "research_metrics_csv",
            "customer_segments_csv",
            "temporal_csv",
            "bvs_comparison_csv",
            "cross_dataset_csv",
            "research_summary_json"
    );

    private final AiServiceProxy aiServiceProxy;

    private String sanitizeDatasetId(String datasetId) {
        if (datasetId == null || !ALLOWED_DATASETS.contains(datasetId)) {
            return "basketiq_synthetic";
        }
        return datasetId;
    }

    private String sanitizeAlgorithm(String algorithm) {
        if (algorithm == null || !ALLOWED_ALGORITHMS.contains(algorithm)) {
            return "fp_growth";
        }
        return "eclat".equals(algorithm) ? "eclat" : "fp_growth";
    }

    private ResponseEntity<Object> unavailableResponse(String message) {
        return ResponseEntity.ok(Map.of(
                "available", false,
                "message", message
        ));
    }

    @GetMapping("/overview")
    public ResponseEntity<Object> getOverview(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId) {
        JsonNode result = aiServiceProxy.getAnalyticsGet(
                "/analytics/overview",
                Map.of("datasetId", sanitizeDatasetId(datasetId))
        );
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("Overview analytics temporarily unavailable");
    }

    @GetMapping("/data-quality")
    public ResponseEntity<Object> getDataQuality(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId) {
        JsonNode result = aiServiceProxy.getAnalyticsGet(
                "/analytics/data-quality",
                Map.of("datasetId", sanitizeDatasetId(datasetId))
        );
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("Data quality analytics temporarily unavailable");
    }

    @GetMapping("/rules")
    public ResponseEntity<Object> getRules(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId,
            @RequestParam(defaultValue = "fpgrowth") String algorithm,
            @RequestParam(defaultValue = "") String search,
            @RequestParam(defaultValue = "ALL") String category,
            @RequestParam(defaultValue = "0.0") double minSupport,
            @RequestParam(defaultValue = "0.0") double minConfidence,
            @RequestParam(defaultValue = "0.0") double minLift,
            @RequestParam(required = false) Integer antecedentLen,
            @RequestParam(required = false) Integer consequentLen,
            @RequestParam(defaultValue = "lift") String sortBy,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "25") int pageSize) {
        Map<String, Object> params = new LinkedHashMap<>();
        params.put("datasetId", sanitizeDatasetId(datasetId));
        params.put("algorithm", sanitizeAlgorithm(algorithm));
        params.put("search", search != null ? search : "");
        params.put("category", category != null ? category : "ALL");
        params.put("minSupport", Math.max(0.0, Math.min(1.0, minSupport)));
        params.put("minConfidence", Math.max(0.0, Math.min(1.0, minConfidence)));
        params.put("minLift", Math.max(0.0, minLift));
        if (antecedentLen != null) {
            params.put("antecedentLen", Math.max(1, Math.min(10, antecedentLen)));
        }
        if (consequentLen != null) {
            params.put("consequentLen", Math.max(1, Math.min(10, consequentLen)));
        }
        params.put("sortBy", sortBy != null ? sortBy : "lift");
        params.put("page", Math.max(1, Math.min(500, page)));
        params.put("pageSize", Math.max(1, Math.min(100, pageSize)));

        JsonNode result = aiServiceProxy.getAnalyticsGet("/analytics/rules", params);
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("Association rules endpoint temporarily unavailable");
    }

    @GetMapping("/network")
    public ResponseEntity<Object> getNetwork(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId,
            @RequestParam(defaultValue = "fpgrowth") String algorithm,
            @RequestParam(defaultValue = "") String productFilter,
            @RequestParam(defaultValue = "ALL") String category,
            @RequestParam(defaultValue = "0.25") double minConfidence,
            @RequestParam(defaultValue = "1.2") double minLift,
            @RequestParam(defaultValue = "35") int maxEdges) {
        Map<String, Object> params = new LinkedHashMap<>();
        params.put("datasetId", sanitizeDatasetId(datasetId));
        params.put("algorithm", sanitizeAlgorithm(algorithm));
        params.put("productFilter", productFilter != null ? productFilter : "");
        params.put("category", category != null ? category : "ALL");
        params.put("minConfidence", Math.max(0.0, Math.min(1.0, minConfidence)));
        params.put("minLift", Math.max(0.0, minLift));
        params.put("maxEdges", Math.max(1, Math.min(60, maxEdges)));

        JsonNode result = aiServiceProxy.getAnalyticsGet("/analytics/network", params);
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("Association network temporarily unavailable");
    }

    @GetMapping("/itemsets")
    public ResponseEntity<Object> getItemsets(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId,
            @RequestParam(defaultValue = "fpgrowth") String algorithm,
            @RequestParam(required = false) Integer length,
            @RequestParam(defaultValue = "") String search,
            @RequestParam(defaultValue = "100") int limit) {
        Map<String, Object> params = new LinkedHashMap<>();
        params.put("datasetId", sanitizeDatasetId(datasetId));
        params.put("algorithm", sanitizeAlgorithm(algorithm));
        if (length != null) {
            params.put("length", Math.max(1, Math.min(10, length)));
        }
        params.put("search", search != null ? search : "");
        params.put("limit", Math.max(1, Math.min(300, limit)));

        JsonNode result = aiServiceProxy.getAnalyticsGet("/analytics/itemsets", params);
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("Itemsets & benchmarks temporarily unavailable");
    }

    @GetMapping("/customers")
    public ResponseEntity<Object> getCustomers(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId) {
        JsonNode result = aiServiceProxy.getAnalyticsGet(
                "/analytics/customers",
                Map.of("datasetId", sanitizeDatasetId(datasetId))
        );
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("Customer analytics temporarily unavailable");
    }

    @GetMapping("/temporal")
    public ResponseEntity<Object> getTemporal(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId) {
        JsonNode result = aiServiceProxy.getAnalyticsGet(
                "/analytics/temporal",
                Map.of("datasetId", sanitizeDatasetId(datasetId))
        );
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("Temporal analytics temporarily unavailable");
    }

    @GetMapping("/bvs-lab/context-options")
    public ResponseEntity<Object> getBvsLabContextOptions(
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId) {
        JsonNode result = aiServiceProxy.getAnalyticsGet(
                "/analytics/bvs-lab/context-options",
                Map.of("datasetId", sanitizeDatasetId(datasetId))
        );
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("BVS Lab context options temporarily unavailable");
    }

    @PostMapping("/bvs-lab/simulate")
    public ResponseEntity<Object> simulateBvsLab(@RequestBody Map<String, Object> payload) {
        JsonNode result = aiServiceProxy.forwardAnalyticsPost("/analytics/bvs-lab/simulate", payload);
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("BVS simulator temporarily unavailable");
    }

    @GetMapping("/research-evaluation")
    public ResponseEntity<Object> getResearchEvaluation() {
        JsonNode result = aiServiceProxy.getAnalyticsGet("/analytics/research-evaluation", Map.of());
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("Research evaluation temporarily unavailable");
    }

    @GetMapping("/assistant-evaluation")
    public ResponseEntity<Object> getAssistantEvaluation() {
        JsonNode result = aiServiceProxy.getAnalyticsGet("/analytics/assistant-evaluation", Map.of());
        return result != null ? ResponseEntity.ok(result) : unavailableResponse("Assistant evaluation temporarily unavailable");
    }

    @GetMapping("/export")
    public ResponseEntity<byte[]> exportReport(
            @RequestParam(defaultValue = "research_summary_json") String type,
            @RequestParam(defaultValue = "basketiq_synthetic") String datasetId) {
        String safeType = (type != null && ALLOWED_EXPORT_TYPES.contains(type)) ? type : "research_summary_json";
        String safeDataset = sanitizeDatasetId(datasetId);
        ResponseEntity<byte[]> upstream = aiServiceProxy.getAnalyticsExport(safeType, safeDataset);
        if (upstream == null || upstream.getBody() == null) {
            byte[] fallback = "{\"available\":false,\"message\":\"Export temporarily unavailable\"}\n"
                    .getBytes(StandardCharsets.UTF_8);
            return ResponseEntity.status(503)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(fallback);
        }

        HttpHeaders headers = new HttpHeaders();
        MediaType contentType = upstream.getHeaders().getContentType();
        headers.setContentType(contentType != null ? contentType : MediaType.APPLICATION_OCTET_STREAM);
        String ext = "research_summary_json".equals(safeType) ? "json" : "csv";
        String filename = "basketiq_" + safeDataset + "_" + safeType.replace("_csv", "").replace("_json", "") + "." + ext;
        headers.setContentDisposition(ContentDisposition.attachment().filename(filename).build());
        return ResponseEntity.ok().headers(headers).body(upstream.getBody());
    }
}
