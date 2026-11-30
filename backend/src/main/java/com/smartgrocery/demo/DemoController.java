package com.smartgrocery.demo;

import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.security.UserPrincipal;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/**
 * Phase 14.4 Payment-Free Smart Supermarket & Personalization Demonstration Controller.
 * Strictly isolated from production Order, Payment, and inventory stock records.
 */
@RestController
@RequestMapping("/api/demo")
@RequiredArgsConstructor
public class DemoController {

    private final DemoService demoService;

    @GetMapping("/profiles")
    public ResponseEntity<ApiResponse<List<Map<String, Object>>>> getProfiles(
            @AuthenticationPrincipal UserPrincipal principal) {
        return ResponseEntity.ok(ApiResponse.success(demoService.getDeterministicProfiles(principal)));
    }

    @PostMapping("/recommendations")
    @SuppressWarnings("unchecked")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getBasketRecommendations(
            @AuthenticationPrincipal UserPrincipal principal,
            @RequestBody Map<String, Object> body) {
        List<Long> productIds = new java.util.ArrayList<>();
        Object rawIds = body.get("cartProductIds");
        if (rawIds instanceof List<?> list) {
            for (Object o : list) {
                if (o != null) productIds.add(Long.valueOf(String.valueOf(o)));
            }
        }
        String profileKey = body.get("demoProfileKey") != null ? String.valueOf(body.get("demoProfileKey")) : null;
        boolean analystMode = Boolean.TRUE.equals(body.get("analystMode"));
        int limit = body.get("limit") instanceof Number ? ((Number) body.get("limit")).intValue() : 6;
        return ResponseEntity.ok(ApiResponse.success(
                demoService.getBasketRecommendations(principal, productIds, profileKey, analystMode, limit)
        ));
    }

    @PostMapping("/simulate-purchase")
    @PreAuthorize("isAuthenticated()")
    @SuppressWarnings("unchecked")
    public ResponseEntity<ApiResponse<Map<String, Object>>> simulatePurchase(
            @AuthenticationPrincipal UserPrincipal principal,
            @RequestBody Map<String, Object> body) {
        List<Map<String, Object>> items = (List<Map<String, Object>>) body.get("items");
        String idempotencyKey = body.get("idempotencyKey") != null ? String.valueOf(body.get("idempotencyKey")) : null;
        String demoProfileKey = body.get("demoProfileKey") != null ? String.valueOf(body.get("demoProfileKey")) : "MY_ACCOUNT";
        return ResponseEntity.ok(ApiResponse.success(
                demoService.simulatePurchase(principal, items, idempotencyKey, demoProfileKey)
        ));
    }

    @GetMapping("/history")
    @PreAuthorize("isAuthenticated()")
    public ResponseEntity<ApiResponse<List<Map<String, Object>>>> getDemoHistory(
            @AuthenticationPrincipal UserPrincipal principal) {
        return ResponseEntity.ok(ApiResponse.success(demoService.getUserDemoHistory(principal)));
    }
}
