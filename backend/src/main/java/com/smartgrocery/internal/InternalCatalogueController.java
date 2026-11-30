package com.smartgrocery.internal;

import com.smartgrocery.cart.CartService;
import com.smartgrocery.cart.dto.CartDto;
import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.product.ProductService;
import com.smartgrocery.product.dto.ProductDto;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageRequest;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/internal")
@RequiredArgsConstructor
public class InternalCatalogueController {

    private final ProductRepository productRepository;
    private final ProductService productService;
    private final CartService cartService;

    @GetMapping("/products/catalogue")
    public ResponseEntity<ApiResponse<List<ProductDto>>> getFullSanitizedCatalogue(
            @RequestParam(defaultValue = "true") boolean storefrontOnly
    ) {
        List<ProductDto> products = productRepository.findAll().stream()
                .filter(p -> !storefrontOnly || (Boolean.TRUE.equals(p.getActive()) && Boolean.TRUE.equals(p.getStorefrontVisible())))
                .map(productService::mapToDto)
                .map(productService::sanitizeForCustomer)
                .collect(Collectors.toList());
        return ResponseEntity.ok(ApiResponse.success(products));
    }

    @GetMapping("/products/search")
    public ResponseEntity<ApiResponse<List<ProductDto>>> searchProducts(
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "10") int limit
    ) {
        var page = productService.searchProducts(null, q, null, null, PageRequest.of(0, limit))
                .map(productService::sanitizeForCustomer);
        return ResponseEntity.ok(ApiResponse.success(page.getContent()));
    }

    @GetMapping("/products/{id}")
    public ResponseEntity<ApiResponse<ProductDto>> getProductById(@PathVariable Long id) {
        ProductDto product = productService.sanitizeForCustomer(productService.getStorefrontProductById(id));
        return ResponseEntity.ok(ApiResponse.success(product));
    }

    @PostMapping("/products/batch")
    public ResponseEntity<ApiResponse<List<ProductDto>>> getProductsBatch(@RequestBody List<Long> ids) {
        List<ProductDto> products = productService.getProductsByIds(ids).stream()
                .map(productService::sanitizeForCustomer)
                .collect(Collectors.toList());
        return ResponseEntity.ok(ApiResponse.success(products));
    }

    @GetMapping("/cart/{userId}")
    public ResponseEntity<ApiResponse<CartDto>> getUserCart(@PathVariable Long userId) {
        CartDto cart = cartService.getCart(userId);
        return ResponseEntity.ok(ApiResponse.success(cart));
    }
}
