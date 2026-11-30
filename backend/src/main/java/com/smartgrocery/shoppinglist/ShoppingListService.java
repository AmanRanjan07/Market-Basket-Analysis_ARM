package com.smartgrocery.shoppinglist;

import com.smartgrocery.cart.CartService;
import com.smartgrocery.cart.dto.AddToCartRequest;
import com.smartgrocery.cart.dto.CartDto;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.common.ResourceNotFoundException;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderItem;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.product.ProductService;
import com.smartgrocery.shoppinglist.dto.*;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class ShoppingListService {

    private final ShoppingListRepository shoppingListRepository;
    private final ShoppingListItemRepository shoppingListItemRepository;
    private final UserRepository userRepository;
    private final ProductRepository productRepository;
    private final ProductService productService;
    private final CartService cartService;
    private final OrderRepository orderRepository;

    @Transactional(readOnly = true)
    public List<ShoppingListDto> getUserShoppingLists(Long userId) {
        return shoppingListRepository.findByUserIdOrderByCreatedAtDesc(userId).stream()
                .map(this::mapToDto)
                .collect(Collectors.toList());
    }

    @Transactional
    public ShoppingListDto createShoppingList(Long userId, CreateShoppingListRequest request) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new ResourceNotFoundException("User not found: " + userId));

        ShoppingList list = ShoppingList.builder()
                .user(user)
                .name(request.getName().trim())
                .build();

        return mapToDto(shoppingListRepository.save(list));
    }

    @Transactional
    public ShoppingListDto addItemToList(Long userId, Long listId, AddListItemRequest request) {
        ShoppingList list = shoppingListRepository.findByIdAndUserId(listId, userId)
                .orElseThrow(() -> new ResourceNotFoundException("Shopping list not found: " + listId));

        Product product = productRepository.findById(request.getProductId())
                .orElseThrow(() -> new ResourceNotFoundException("Product not found: " + request.getProductId()));

        Optional<ShoppingListItem> existingItem = shoppingListItemRepository.findByShoppingListIdAndProductId(list.getId(), product.getId());
        if (existingItem.isPresent()) {
            ShoppingListItem item = existingItem.get();
            item.setQuantity(item.getQuantity() + request.getQuantity());
            shoppingListItemRepository.save(item);
        } else {
            ShoppingListItem newItem = ShoppingListItem.builder()
                    .shoppingList(list)
                    .product(product)
                    .quantity(request.getQuantity())
                    .build();
            shoppingListItemRepository.save(newItem);
        }

        return mapToDto(shoppingListRepository.findById(listId).orElse(list));
    }

    @Transactional
    public ShoppingListDto removeItemFromList(Long userId, Long listId, Long productId) {
        ShoppingList list = shoppingListRepository.findByIdAndUserId(listId, userId)
                .orElseThrow(() -> new ResourceNotFoundException("Shopping list not found: " + listId));

        shoppingListItemRepository.deleteByShoppingListIdAndProductId(list.getId(), productId);
        return mapToDto(shoppingListRepository.findById(listId).orElse(list));
    }

    @Transactional
    public void deleteShoppingList(Long userId, Long listId) {
        ShoppingList list = shoppingListRepository.findByIdAndUserId(listId, userId)
                .orElseThrow(() -> new ResourceNotFoundException("Shopping list not found: " + listId));
        shoppingListRepository.delete(list);
    }

    @Transactional
    public CartDto transferListToCart(Long userId, Long listId, List<Long> productIds) {
        ShoppingList list = shoppingListRepository.findByIdAndUserId(listId, userId)
                .orElseThrow(() -> new ResourceNotFoundException("Shopping list not found: " + listId));

        for (ShoppingListItem item : list.getItems()) {
            if (productIds == null || productIds.isEmpty() || productIds.contains(item.getProduct().getId())) {
                if (item.getProduct().getActive() && item.getProduct().getStockQuantity() > 0) {
                    int qty = Math.min(item.getQuantity(), item.getProduct().getStockQuantity());
                    cartService.addToCart(userId, AddToCartRequest.builder()
                            .productId(item.getProduct().getId())
                            .quantity(qty)
                            .build());
                }
            }
        }

        return cartService.getCart(userId);
    }

    @Transactional
    public CartDto reorderPastOrder(Long userId, Long orderId) {
        Order order = orderRepository.findByIdAndUserId(orderId, userId)
                .orElseThrow(() -> new ResourceNotFoundException("Order not found: " + orderId));

        for (OrderItem item : order.getItems()) {
            Product product = item.getProduct();
            if (product != null && product.getActive() && product.getStockQuantity() > 0) {
                int qty = Math.min(item.getQuantity(), product.getStockQuantity());
                cartService.addToCart(userId, AddToCartRequest.builder()
                        .productId(product.getId())
                        .quantity(qty)
                        .build());
            }
        }

        return cartService.getCart(userId);
    }

    private ShoppingListDto mapToDto(ShoppingList list) {
        List<ShoppingListItemDto> itemDtos = (list.getItems() != null ? list.getItems() : new ArrayList<ShoppingListItem>()).stream()
                .map(item -> ShoppingListItemDto.builder()
                        .id(item.getId())
                        .product(productService.mapToDto(item.getProduct()))
                        .quantity(item.getQuantity())
                        .build())
                .collect(Collectors.toList());

        return ShoppingListDto.builder()
                .id(list.getId())
                .name(list.getName())
                .items(itemDtos)
                .createdAt(list.getCreatedAt())
                .build();
    }
}
