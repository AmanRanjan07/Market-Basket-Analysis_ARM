package com.smartgrocery.cart;

import com.smartgrocery.cart.dto.AddToCartRequest;
import com.smartgrocery.cart.dto.CartDto;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.product.ProductService;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class CartServiceTest {

    @Mock
    private CartRepository cartRepository;

    @Mock
    private CartItemRepository cartItemRepository;

    @Mock
    private ProductRepository productRepository;

    @Mock
    private UserRepository userRepository;

    @Mock
    private ProductService productService;

    @InjectMocks
    private CartService cartService;

    private User sampleUser;
    private Cart sampleCart;
    private Product activeProduct;

    @BeforeEach
    void setUp() {
        sampleUser = User.builder().id(1L).email("user@example.com").name("User").build();
        sampleCart = Cart.builder().id(10L).user(sampleUser).items(new ArrayList<>()).build();
        activeProduct = Product.builder()
                .id(100L)
                .name("Organic Apples")
                .price(new BigDecimal("120.00"))
                .stockQuantity(10)
                .active(true)
                .build();
    }

    @Test
    void testAddToCart_Success() {
        when(cartRepository.findByUserId(1L)).thenReturn(Optional.of(sampleCart));
        when(productRepository.findById(100L)).thenReturn(Optional.of(activeProduct));
        when(cartItemRepository.findByCartIdAndProductId(10L, 100L)).thenReturn(Optional.empty());

        AddToCartRequest request = AddToCartRequest.builder()
                .productId(100L)
                .quantity(2)
                .build();

        CartDto result = cartService.addToCart(1L, request);

        assertNotNull(result);
        verify(cartItemRepository, times(1)).save(any(CartItem.class));
    }

    @Test
    void testAddToCart_ExceedsStock_ThrowsBadRequest() {
        when(cartRepository.findByUserId(1L)).thenReturn(Optional.of(sampleCart));
        when(productRepository.findById(100L)).thenReturn(Optional.of(activeProduct));
        when(cartItemRepository.findByCartIdAndProductId(10L, 100L)).thenReturn(Optional.empty());

        AddToCartRequest request = AddToCartRequest.builder()
                .productId(100L)
                .quantity(15) // Stock is only 10
                .build();

        assertThrows(BadRequestException.class, () -> cartService.addToCart(1L, request));
    }

    @Test
    void testAddToCart_InactiveProduct_ThrowsBadRequest() {
        activeProduct.setActive(false);
        when(cartRepository.findByUserId(1L)).thenReturn(Optional.of(sampleCart));
        when(productRepository.findById(100L)).thenReturn(Optional.of(activeProduct));

        AddToCartRequest request = AddToCartRequest.builder()
                .productId(100L)
                .quantity(1)
                .build();

        assertThrows(BadRequestException.class, () -> cartService.addToCart(1L, request));
    }
}
