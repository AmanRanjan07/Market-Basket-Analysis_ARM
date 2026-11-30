package com.smartgrocery.review;

import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.review.dto.ReviewDto;
import com.smartgrocery.review.dto.ReviewRequest;
import com.smartgrocery.security.UserPrincipal;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class ReviewController {

    private final ReviewService reviewService;

    @GetMapping("/products/{productId}/reviews")
    public ResponseEntity<ApiResponse<List<ReviewDto>>> getProductReviews(@PathVariable Long productId) {
        List<ReviewDto> reviews = reviewService.getReviewsForProduct(productId);
        return ResponseEntity.ok(ApiResponse.success(reviews));
    }

    @PostMapping("/reviews")
    public ResponseEntity<ApiResponse<ReviewDto>> submitReview(
            @AuthenticationPrincipal UserPrincipal principal,
            @Valid @RequestBody ReviewRequest request
    ) {
        ReviewDto review = reviewService.addOrUpdateReview(principal.getId(), request);
        return ResponseEntity.ok(ApiResponse.success(review, "Review submitted successfully"));
    }

    @DeleteMapping("/reviews/{reviewId}")
    public ResponseEntity<ApiResponse<Void>> deleteReview(
            @AuthenticationPrincipal UserPrincipal principal,
            @PathVariable Long reviewId
    ) {
        reviewService.deleteReview(principal.getId(), reviewId);
        return ResponseEntity.ok(ApiResponse.success(null, "Review deleted"));
    }
}
