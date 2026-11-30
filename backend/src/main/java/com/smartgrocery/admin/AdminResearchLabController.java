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
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Admin-only Phase 14.2 Interactive Market Basket Analysis Research Lab Controller.
 * Enforces RBAC, upload size bounds, and safe session/export parameter validation
 * before proxying to the isolated Python Research Lab engine.
 */
@RestController
@RequestMapping("/api/admin/research-lab")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class AdminResearchLabController {

    private static final long MAX_UPLOAD_BYTES = 5L * 1024L * 1024L;
    private static final Pattern SESSION_ID_PATTERN = Pattern.compile("^[a-zA-Z0-9_-]{4,48}$");
    private static final Set<String> ALLOWED_DATASETS = Set.of(
            "classroom_demo",
            "basketiq_synthetic",
            "legacy_instacart",
            "uci_online_retail_ii",
            "upload_csv"
    );
    private static final Set<String> ALLOWED_EXPORTS = Set.of(
            "cleaned_csv",
            "preprocessing_json",
            "itemsets_csv",
            "rules_csv",
            "recommendations_json",
            "manifest_json"
    );

    private final AiServiceProxy aiServiceProxy;

    private String sanitizeSessionId(String sessionId) {
        if (sessionId == null || !SESSION_ID_PATTERN.matcher(sessionId).matches()) {
            throw new IllegalArgumentException("Invalid research lab sessionId");
        }
        return sessionId;
    }

    private ResponseEntity<Object> handleAiResult(JsonNode result, String unavailableMessage) {
        if (result == null) {
            return ResponseEntity.status(503).body(Map.of("available", false, "message", unavailableMessage));
        }
        if (result.has("detail") && !result.has("session_id") && !result.has("filename")) {
            return ResponseEntity.badRequest().body(Map.of(
                    "available", false,
                    "message", result.get("detail").asText()
            ));
        }
        return ResponseEntity.ok(result);
    }

    @GetMapping("/template")
    public ResponseEntity<byte[]> downloadTemplate() {
        ResponseEntity<byte[]> upstream = aiServiceProxy.getResearchLabBinary("/research-lab/template", Map.of());
        if (upstream == null || upstream.getBody() == null) {
            return ResponseEntity.status(503)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body("{\"available\":false,\"message\":\"Template unavailable\"}".getBytes(StandardCharsets.UTF_8));
        }
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.parseMediaType("text/csv"));
        headers.setContentDisposition(ContentDisposition.attachment().filename("basketiq_research_lab_template.csv").build());
        return ResponseEntity.ok().headers(headers).body(upstream.getBody());
    }

    @PostMapping(value = "/inspect-csv", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<Object> inspectCsv(@RequestParam("file") MultipartFile file) throws IOException {
        if (file == null || file.isEmpty()) {
            return ResponseEntity.badRequest().body(Map.of("available", false, "message", "CSV file is empty"));
        }
        if (file.getSize() > MAX_UPLOAD_BYTES) {
            return ResponseEntity.badRequest().body(Map.of("available", false, "message", "CSV file exceeds 5 MB limit"));
        }
        JsonNode result = aiServiceProxy.forwardResearchLabMultipart(
                "/research-lab/inspect-csv",
                Map.of(),
                file.getBytes(),
                file.getOriginalFilename()
        );
        return handleAiResult(result, "CSV inspector temporarily unavailable");
    }

    @PostMapping(value = "/sessions", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<Object> createSession(
            @RequestParam(defaultValue = "classroom_demo") String datasetId,
            @RequestParam(required = false) String columnMappingJson,
            @RequestParam(value = "file", required = false) MultipartFile file) throws IOException {
        if (!ALLOWED_DATASETS.contains(datasetId)) {
            return ResponseEntity.badRequest().body(Map.of("available", false, "message", "Unsupported datasetId"));
        }
        byte[] fileBytes = null;
        String fileName = null;
        if ("upload_csv".equals(datasetId)) {
            if (file == null || file.isEmpty()) {
                return ResponseEntity.badRequest().body(Map.of("available", false, "message", "CSV file is required for upload_csv"));
            }
            if (file.getSize() > MAX_UPLOAD_BYTES) {
                return ResponseEntity.badRequest().body(Map.of("available", false, "message", "CSV file exceeds 5 MB limit"));
            }
            fileBytes = file.getBytes();
            fileName = file.getOriginalFilename();
        }
        Map<String, String> fields = new LinkedHashMap<>();
        fields.put("datasetId", datasetId);
        if (columnMappingJson != null && !columnMappingJson.isBlank()) {
            fields.put("columnMappingJson", columnMappingJson);
        }
        JsonNode result = aiServiceProxy.forwardResearchLabMultipart(
                "/research-lab/sessions",
                fields,
                fileBytes,
                fileName
        );
        return handleAiResult(result, "Research Lab session creation unavailable");
    }

    @GetMapping("/sessions/{sessionId}/eda")
    public ResponseEntity<Object> getEda(@PathVariable String sessionId) {
        String safeId = sanitizeSessionId(sessionId);
        JsonNode result = aiServiceProxy.getAnalyticsGet("/research-lab/sessions/" + safeId + "/eda", Map.of());
        return handleAiResult(result, "Research Lab EDA unavailable");
    }

    @PostMapping("/sessions/{sessionId}/mine")
    public ResponseEntity<Object> runMining(
            @PathVariable String sessionId,
            @RequestBody Map<String, Object> payload) {
        String safeId = sanitizeSessionId(sessionId);
        JsonNode result = aiServiceProxy.forwardAnalyticsPost("/research-lab/sessions/" + safeId + "/mine", payload);
        return handleAiResult(result, "Research Lab mining engine unavailable");
    }

    @GetMapping("/sessions/{sessionId}/intelligence")
    public ResponseEntity<Object> getIntelligence(@PathVariable String sessionId) {
        String safeId = sanitizeSessionId(sessionId);
        JsonNode result = aiServiceProxy.getAnalyticsGet("/research-lab/sessions/" + safeId + "/intelligence", Map.of());
        return handleAiResult(result, "Research Lab customer & temporal intelligence unavailable");
    }

    @PostMapping("/sessions/{sessionId}/recommend")
    public ResponseEntity<Object> recommend(
            @PathVariable String sessionId,
            @RequestBody Map<String, Object> payload) {
        String safeId = sanitizeSessionId(sessionId);
        JsonNode result = aiServiceProxy.forwardAnalyticsPost("/research-lab/sessions/" + safeId + "/recommend", payload);
        return handleAiResult(result, "Research Lab recommendation engine unavailable");
    }

    @GetMapping("/sessions/{sessionId}/export")
    public ResponseEntity<byte[]> exportArtifact(
            @PathVariable String sessionId,
            @RequestParam(defaultValue = "manifest_json") String type) {
        String safeId = sanitizeSessionId(sessionId);
        String safeType = ALLOWED_EXPORTS.contains(type) ? type : "manifest_json";
        ResponseEntity<byte[]> upstream = aiServiceProxy.getResearchLabBinary(
                "/research-lab/sessions/" + safeId + "/export",
                Map.of("type", safeType)
        );
        if (upstream == null || upstream.getBody() == null) {
            return ResponseEntity.status(503)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body("{\"available\":false,\"message\":\"Export unavailable\"}".getBytes(StandardCharsets.UTF_8));
        }
        HttpHeaders headers = new HttpHeaders();
        MediaType contentType = upstream.getHeaders().getContentType();
        headers.setContentType(contentType != null ? contentType : MediaType.APPLICATION_OCTET_STREAM);
        String ext = safeType.endsWith("_csv") ? "csv" : "json";
        headers.setContentDisposition(
                ContentDisposition.attachment()
                        .filename("basketiq_lab_" + safeId + "_" + safeType.replace("_csv", "").replace("_json", "") + "." + ext)
                        .build()
        );
        return ResponseEntity.ok().headers(headers).body(upstream.getBody());
    }
}
