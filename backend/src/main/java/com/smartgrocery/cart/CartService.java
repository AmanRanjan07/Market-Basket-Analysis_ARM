package com.smartgrocery.cart;

import com.smartgrocery.cart.dto.*;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.common.ResourceNotFoundException;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.product.ProductService;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

@Service
@RequiredArgsConstructor
public class CartService {

    private final CartRepository cartRepository;
    private final CartItemRepository cartItemRepository;
    private final ProductRepository productRepository;
    private final UserRepository userRepository;
    private final ProductService productService;

    @Transactional
    public Cart getOrCreateCartForUser(Long userId) {
        return cartRepository.findByUserId(userId).orElseGet(() -> {
            User user = userRepository.findById(userId)
                    .orElseThrow(() -> new ResourceNotFoundException("User not found with id: " + userId));
            Cart newCart = Cart.builder().user(user).build();
            return cartRepository.save(newCart);
        });
    }

    @Transactional
    public CartDto getCart(Long userId) {
        Cart cart = getOrCreateCartForUser(userId);
        return mapToDto(cart);
    }

    @Transactional
    public CartDto addToCart(Long userId, AddToCartRequest request) {
        Cart cart = getOrCreateCartForUser(userId);
        Product product = productRepository.findById(request.getProductId())
                .orElseThrow(() -> new ResourceNotFoundException("Product not found with id: " + request.getProductId()));

        if (!Boolean.TRUE.equals(product.getActive()) || !Boolean.TRUE.equals(product.getStorefrontVisible())) {
            throw new BadRequestException("Product '" + product.getName() + "' is not currently available on the storefront.");
        }

        Optional<CartItem> existingItemOpt = cartItemRepository.findByCartIdAndProductId(cart.getId(), product.getId());
        int newQuantity = request.getQuantity();

        if (existingItemOpt.isPresent()) {
            CartItem existingItem = existingItemOpt.get();
            newQuantity += existingItem.getQuantity();
            if (newQuantity > product.getStockQuantity()) {
                throw new BadRequestException("Requested quantity (" + newQuantity + ") exceeds available stock (" + product.getStockQuantity() + ").");
            }
            existingItem.setQuantity(newQuantity);
            cartItemRepository.save(existingItem);
        } else {
            if (newQuantity > product.getStockQuantity()) {
                throw new BadRequestException("Requested quantity (" + newQuantity + ") exceeds available stock (" + product.getStockQuantity() + ").");
            }
            CartItem newItem = CartItem.builder()
                    .cart(cart)
                    .product(product)
                    .quantity(newQuantity)
                    .build();
            CartItem savedItem = cartItemRepository.save(newItem);
            if (cart.getItems() == null) {
                cart.setItems(new ArrayList<>());
            }
            cart.getItems().add(savedItem != null ? savedItem : newItem);
        }

        return getCart(userId);
    }

    @Transactional
    public CartDto updateCartItem(Long userId, Long itemId, UpdateCartItemRequest request) {
        Cart cart = getOrCreateCartForUser(userId);
        CartItem item = cartItemRepository.findById(itemId)
                .orElseThrow(() -> new ResourceNotFoundException("Cart item not found with id: " + itemId));

        if (!item.getCart().getId().equals(cart.getId())) {
            throw new BadRequestException("Item does not belong to user's cart.");
        }

        if (request.getQuantity() == 0) {
            cartItemRepository.delete(item);
        } else {
            Product product = item.getProduct();
            if (!Boolean.TRUE.equals(product.getActive()) || !Boolean.TRUE.equals(product.getStorefrontVisible())) {
                throw new BadRequestException("Product '" + product.getName() + "' is not currently available on the storefront.");
            }
            if (request.getQuantity() > product.getStockQuantity()) {
                throw new BadRequestException("Requested quantity exceeds available stock (" + product.getStockQuantity() + ").");
            }
            item.setQuantity(request.getQuantity());
            cartItemRepository.save(item);
        }

        return getCart(userId);
    }

    @Transactional
    public CartDto removeCartItem(Long userId, Long itemId) {
        Cart cart = getOrCreateCartForUser(userId);
        CartItem item = cartItemRepository.findById(itemId)
                .orElseThrow(() -> new ResourceNotFoundException("Cart item not found with id: " + itemId));

        if (!item.getCart().getId().equals(cart.getId())) {
            throw new BadRequestException("Item does not belong to user's cart.");
        }

        cartItemRepository.delete(item);
        if (cart.getItems() != null) {
            cart.getItems().remove(item);
        }
        return getCart(userId);
    }

    @Transactional
    public void clearCart(Long userId) {
        Cart cart = getOrCreateCartForUser(userId);
        cartItemRepository.deleteByCartId(cart.getId());
        if (cart.getItems() != null) {
            cart.getItems().clear();
        }
    }

    public CartDto mapToDto(Cart cart) {
        List<CartItem> items = cart.getItems() != null ? cart.getItems() : new ArrayList<>();
        List<CartItemDto> itemDtos = new ArrayList<>();
        BigDecimal subtotal = BigDecimal.ZERO;
        int totalItemCount = 0;

        for (CartItem item : items) {
            BigDecimal lineTotal = item.getProduct().getPrice().multiply(BigDecimal.valueOf(item.getQuantity()));
            subtotal = subtotal.add(lineTotal);
            totalItemCount += item.getQuantity();

            itemDtos.add(CartItemDto.builder()
                    .id(item.getId())
                    .product(productService.sanitizeForCustomer(productService.mapToDto(item.getProduct())))
                    .quantity(item.getQuantity())
                    .lineTotal(lineTotal)
                    .build());
        }

        // Delivery fee: ₹40 if subtotal < ₹500, else FREE (₹0)
        BigDecimal deliveryFee = BigDecimal.ZERO;
        if (subtotal.compareTo(BigDecimal.ZERO) > 0 && subtotal.compareTo(new BigDecimal("500.00")) < 0) {
            deliveryFee = new BigDecimal("40.00");
        }

        BigDecimal discount = BigDecimal.ZERO;
        BigDecimal totalAmount = subtotal.add(deliveryFee).subtract(discount);

        return CartDto.builder()
                .id(cart.getId())
                .items(itemDtos)
                .totalItemCount(totalItemCount)
                .subtotal(subtotal)
                .deliveryFee(deliveryFee)
                .discount(discount)
                .totalAmount(totalAmount)
                .build();
    }
}
