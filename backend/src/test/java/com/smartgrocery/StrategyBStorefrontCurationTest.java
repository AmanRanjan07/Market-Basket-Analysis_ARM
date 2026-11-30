package com.smartgrocery;

import com.smartgrocery.cart.CartService;
import com.smartgrocery.cart.dto.AddToCartRequest;
import com.smartgrocery.common.BadRequestException;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderItem;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.order.OrderStatus;
import com.smartgrocery.product.CatalogueSeederService;
import com.smartgrocery.product.Product;
import com.smartgrocery.product.ProductRepository;
import com.smartgrocery.product.ProductService;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.List;

import static org.hamcrest.Matchers.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class StrategyBStorefrontCurationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private CatalogueSeederService seederService;

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private ProductService productService;

    @Autowired
    private CartService cartService;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private OrderRepository orderRepository;

    @BeforeEach
    void ensureSeeded() {
        seederService.seedDefaultCatalogue(false);
    }

    @Test
    void storefrontShows80ProductsWhileResearchCataloguePreserves180() throws Exception {
        long researchCount = productRepository.countByActiveTrue();
        long biqResearchCount = productRepository.findAll().stream()
                .filter(p -> p.getSku() != null && p.getSku().startsWith("BIQ-") && Boolean.TRUE.equals(p.getActive()))
                .count();
        long storefrontCount = productRepository.findAll().stream()
                .filter(p -> p.getSku() != null && p.getSku().startsWith("BIQ-")
                        && Boolean.TRUE.equals(p.getActive()) && Boolean.TRUE.equals(p.getStorefrontVisible()))
                .count();

        assertTrue(researchCount >= 180L, "Full 180-product research catalogue must remain active in DB");
        assertEquals(180L, biqResearchCount, "All 180 BIQ research SKUs must remain active in DB");
        assertEquals(80L, storefrontCount, "Curated Strategy B storefront must expose exactly 80 BIQ products");

        mockMvc.perform(get("/api/products").param("page", "0").param("size", "100"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success", is(true)))
                .andExpect(jsonPath("$.data.totalElements", greaterThanOrEqualTo(80)))
                .andExpect(jsonPath("$.data.totalElements", lessThan(180)));
    }

    @Test
    void hiddenProductIsNotAccessibleViaPublicEndpointOrAddToCart() throws Exception {
        Product hidden = productRepository.findAll().stream()
                .filter(p -> Boolean.TRUE.equals(p.getActive()) && !Boolean.TRUE.equals(p.getStorefrontVisible()))
                .findFirst()
                .orElseThrow();

        mockMvc.perform(get("/api/products/" + hidden.getId()))
                .andExpect(status().isNotFound());

        User user = userRepository.findAll().stream().findFirst().orElseThrow();
        AddToCartRequest req = new AddToCartRequest();
        req.setProductId(hidden.getId());
        req.setQuantity(1);

        assertThrows(BadRequestException.class, () -> cartService.addToCart(user.getId(), req));
    }

    @Test
    void recommendationActiveSkusContainOnlyStorefrontVisibleProducts() {
        List<String> activeSkus = productService.getActiveSkus();
        assertEquals(80, activeSkus.stream().filter(s -> s.startsWith("BIQ-")).count());
        for (String sku : activeSkus) {
            Product p = productRepository.findBySku(sku).orElseThrow();
            assertTrue(Boolean.TRUE.equals(p.getStorefrontVisible()), "Recommendation SKU must be storefrontVisible: " + sku);
        }
    }

    @Test
    @Transactional
    void historicalOrdersReferencingHiddenProductsRemainReadable() {
        Product hidden = productRepository.findAll().stream()
                .filter(p -> Boolean.TRUE.equals(p.getActive()) && !Boolean.TRUE.equals(p.getStorefrontVisible()))
                .findFirst()
                .orElseThrow();
        User user = userRepository.findAll().stream().findFirst().orElseThrow();

        Order order = Order.builder()
                .orderNumber("ORD-HIST-TEST-001")
                .user(user)
                .subtotal(hidden.getPrice())
                .deliveryFee(BigDecimal.ZERO)
                .discount(BigDecimal.ZERO)
                .totalAmount(hidden.getPrice())
                .currency("INR")
                .orderStatus(OrderStatus.CONFIRMED)
                .shippingAddress("Test Campus Hostel")
                .phone("9999999999")
                .build();
        OrderItem item = OrderItem.builder()
                .order(order)
                .product(hidden)
                .productNameSnapshot(hidden.getName())
                .unitPriceSnapshot(hidden.getPrice())
                .quantity(1)
                .lineTotal(hidden.getPrice())
                .build();
        order.setItems(List.of(item));
        Order saved = orderRepository.save(order);

        Order loaded = orderRepository.findById(saved.getId()).orElseThrow();
        assertEquals(1, loaded.getItems().size());
        assertEquals(hidden.getName(), loaded.getItems().get(0).getProductNameSnapshot());
    }
}
