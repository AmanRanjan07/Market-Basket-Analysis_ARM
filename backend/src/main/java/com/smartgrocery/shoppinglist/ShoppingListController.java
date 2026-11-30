package com.smartgrocery.shoppinglist;

import com.smartgrocery.cart.dto.CartDto;
import com.smartgrocery.common.ApiResponse;
import com.smartgrocery.security.UserPrincipal;
import com.smartgrocery.shoppinglist.dto.AddListItemRequest;
import com.smartgrocery.shoppinglist.dto.CreateShoppingListRequest;
import com.smartgrocery.shoppinglist.dto.ShoppingListDto;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/shopping-lists")
@RequiredArgsConstructor
public class ShoppingListController {

    private final ShoppingListService shoppingListService;

    @GetMapping
    public ResponseEntity<ApiResponse<List<ShoppingListDto>>> getLists(@AuthenticationPrincipal UserPrincipal principal) {
        List<ShoppingListDto> lists = shoppingListService.getUserShoppingLists(principal.getId());
        return ResponseEntity.ok(ApiResponse.success(lists));
    }

    @PostMapping
    public ResponseEntity<ApiResponse<ShoppingListDto>> createList(
            @AuthenticationPrincipal UserPrincipal principal,
            @Valid @RequestBody CreateShoppingListRequest request
    ) {
        ShoppingListDto list = shoppingListService.createShoppingList(principal.getId(), request);
        return ResponseEntity.ok(ApiResponse.success(list, "Shopping list created"));
    }

    @PostMapping("/{id}/items")
    public ResponseEntity<ApiResponse<ShoppingListDto>> addItemToList(
            @AuthenticationPrincipal UserPrincipal principal,
            @PathVariable Long id,
            @Valid @RequestBody AddListItemRequest request
    ) {
        ShoppingListDto list = shoppingListService.addItemToList(principal.getId(), id, request);
        return ResponseEntity.ok(ApiResponse.success(list, "Item added to shopping list"));
    }

    @DeleteMapping("/{id}/items/{productId}")
    public ResponseEntity<ApiResponse<ShoppingListDto>> removeItemFromList(
            @AuthenticationPrincipal UserPrincipal principal,
            @PathVariable Long id,
            @PathVariable Long productId
    ) {
        ShoppingListDto list = shoppingListService.removeItemFromList(principal.getId(), id, productId);
        return ResponseEntity.ok(ApiResponse.success(list, "Item removed from shopping list"));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<ApiResponse<Void>> deleteList(
            @AuthenticationPrincipal UserPrincipal principal,
            @PathVariable Long id
    ) {
        shoppingListService.deleteShoppingList(principal.getId(), id);
        return ResponseEntity.ok(ApiResponse.success(null, "Shopping list deleted"));
    }

    @PostMapping("/{id}/transfer-to-cart")
    public ResponseEntity<ApiResponse<CartDto>> transferToCart(
            @AuthenticationPrincipal UserPrincipal principal,
            @PathVariable Long id,
            @RequestBody(required = false) List<Long> productIds
    ) {
        CartDto cart = shoppingListService.transferListToCart(principal.getId(), id, productIds);
        return ResponseEntity.ok(ApiResponse.success(cart, "Items transferred to cart successfully"));
    }

    @PostMapping("/reorder/{orderId}")
    public ResponseEntity<ApiResponse<CartDto>> reorderPastOrder(
            @AuthenticationPrincipal UserPrincipal principal,
            @PathVariable Long orderId
    ) {
        CartDto cart = shoppingListService.reorderPastOrder(principal.getId(), orderId);
        return ResponseEntity.ok(ApiResponse.success(cart, "Past order items added to cart"));
    }
}
