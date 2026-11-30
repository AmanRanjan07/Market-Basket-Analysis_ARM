package com.smartgrocery.cart;

import com.smartgrocery.cart.dto.AddToCartRequest;
import com.smartgrocery.cart.dto.CartDto;
import com.smartgrocery.cart.dto.UpdateCartItemRequest;
import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.security.UserPrincipal;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/cart")
@RequiredArgsConstructor
public class CartController {

    private final CartService cartService;

    @GetMapping
    public ResponseEntity<ApiResponse<CartDto>> getCart(@AuthenticationPrincipal UserPrincipal principal) {
        CartDto cart = cartService.getCart(principal.getId());
        return ResponseEntity.ok(ApiResponse.success(cart));
    }

    @PostMapping("/items")
    public ResponseEntity<ApiResponse<CartDto>> addToCart(@AuthenticationPrincipal UserPrincipal principal,
                                                          @Valid @RequestBody AddToCartRequest request) {
        CartDto cart = cartService.addToCart(principal.getId(), request);
        return ResponseEntity.ok(ApiResponse.success(cart, "Item added to cart"));
    }

    @PutMapping("/items/{itemId}")
    public ResponseEntity<ApiResponse<CartDto>> updateCartItem(@AuthenticationPrincipal UserPrincipal principal,
                                                               @PathVariable Long itemId,
                                                               @Valid @RequestBody UpdateCartItemRequest request) {
        CartDto cart = cartService.updateCartItem(principal.getId(), itemId, request);
        return ResponseEntity.ok(ApiResponse.success(cart, "Cart item updated"));
    }

    @DeleteMapping("/items/{itemId}")
    public ResponseEntity<ApiResponse<CartDto>> removeCartItem(@AuthenticationPrincipal UserPrincipal principal,
                                                               @PathVariable Long itemId) {
        CartDto cart = cartService.removeCartItem(principal.getId(), itemId);
        return ResponseEntity.ok(ApiResponse.success(cart, "Item removed from cart"));
    }

    @DeleteMapping("/clear")
    public ResponseEntity<ApiResponse<Void>> clearCart(@AuthenticationPrincipal UserPrincipal principal) {
        cartService.clearCart(principal.getId());
        return ResponseEntity.ok(ApiResponse.success(null, "Cart cleared successfully"));
    }
}
