package com.smartgrocery;

import com.smartgrocery.category.Category;
import com.smartgrocery.category.CategoryRepository;
import com.smartgrocery.order.Order;
import com.smartgrocery.order.OrderItem;
import com.smartgrocery.order.OrderRepository;
import com.smartgrocery.order.OrderStatus;
import com.smartgrocery.product.*;
import com.smartgrocery.user.User;
import com.smartgrocery.user.UserRepository;
import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.math.BigDecimal;
import java.util.List;

import static org.hamcrest.Matchers.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class Phase3CatalogueAndBridgeTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private CatalogueSeederService seederService;

    @Autowired
    private CategoryRepository categoryRepository;

    @Autowired
    private ProductRepository productRepository;

    @Autowired
    private ProductExternalMappingRepository mappingRepository;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private OrderRepository orderRepository;

    @BeforeEach
    void cleanDb() {
        orderRepository.deleteAll();
        mappingRepository.deleteAll();
        productRepository.deleteAll();
        categoryRepository.deleteAll();
        userRepository.deleteAll();
    }

    @Test
    void flywayV1ToV3MigrationsApplyCleanlyOnIsolatedDatabaseAndPreserveLegacyHistory() {
        DriverManagerDataSource ds = new DriverManagerDataSource();
        ds.setDriverClassName("org.h2.Driver");
        ds.setUrl("jdbc:h2:mem:flyway_v3_check;DB_CLOSE_DELAY=-1;MODE=MySQL;DATABASE_TO_LOWER=TRUE");
        ds.setUsername("sa");
        ds.setPassword("");

        Flyway flyway = Flyway.configure()
                .dataSource(ds)
                .locations("classpath:db/migration")
                .load();

        var result = flyway.migrate();
        assertTrue(result.migrationsExecuted >= 3);

        JdbcTemplate jdbc = new JdbcTemplate(ds);
        Integer legacyCount = jdbc.queryForObject("SELECT COUNT(*) FROM products WHERE provenance = 'LEGACY_SEED'", Integer.class);
        assertEquals(30, legacyCount);

        String tomatoName = jdbc.queryForObject("SELECT name FROM products WHERE id = 1", String.class);
        assertEquals("Fresh Red Tomatoes (Tamatar)", tomatoName);

        Integer reviewsCount = jdbc.queryForObject("SELECT COUNT(*) FROM reviews", Integer.class);
        assertEquals(3, reviewsCount);

        Integer extMapTableExists = jdbc.queryForObject("SELECT COUNT(*) FROM product_external_mapping", Integer.class);
        assertEquals(0, extMapTableExists);
    }

    @Test
    void seederSupportsDryRunIsIdempotentAndSeeds180ProductsAcross10Categories() {
        // Dry-run does not persist anything
        var dryReport = seederService.seedDefaultCatalogue(true);
        assertTrue(dryReport.isDryRun());
        assertEquals(10, dryReport.getCategoriesInserted());
        assertEquals(180, dryReport.getProductsInserted());
        assertEquals(0, dryReport.getProductsRejected());
        assertEquals(0, productRepository.count());

        // First real run inserts 10 categories, 180 products, 180 mappings
        var run1 = seederService.seedDefaultCatalogue(false);
        assertFalse(run1.isDryRun());
        assertEquals(10, run1.getCategoriesInserted());
        assertEquals(180, run1.getProductsInserted());
        assertEquals(0, run1.getProductsRejected());
        assertEquals(180, run1.getMappingsCreated());

        // Second run is strictly idempotent: 0 inserts, 0 updates, 180 skipped
        var run2 = seederService.seedDefaultCatalogue(false);
        assertEquals(0, run2.getCategoriesInserted());
        assertEquals(0, run2.getCategoriesUpdated());
        assertEquals(10, run2.getCategoriesSkipped());
        assertEquals(0, run2.getProductsInserted());
        assertEquals(0, run2.getProductsUpdated());
        assertEquals(180, run2.getProductsSkipped());
        assertEquals(0, run2.getMappingsCreated());

        List<Category> activeCats = categoryRepository.findByActiveTrueOrderByDisplayOrderAscIdAsc();
        assertEquals(10, activeCats.size());
        assertEquals("Staples & Essentials", activeCats.get(0).getName());
        assertEquals("Fresh Produce", activeCats.get(9).getName());

        assertEquals(180, productRepository.countByActiveTrue());
        assertEquals(180, mappingRepository.findBySourceDataset("basketiq_synthetic").size());
    }

    @Test
    void catalogueApiPaginationAndCategoryFilterWorkAfterSeeding() throws Exception {
        seederService.seedDefaultCatalogue(false);
        Category staples = categoryRepository.findBySlug("staples-essentials").orElseThrow();

        mockMvc.perform(get("/api/categories"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data", hasSize(10)));

        mockMvc.perform(get("/api/products").param("page", "0").param("size", "24"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.totalElements").value(80))
                .andExpect(jsonPath("$.data.totalPages").value(4))
                .andExpect(jsonPath("$.data.content", hasSize(24)));

        mockMvc.perform(get("/api/products").param("categoryId", staples.getId().toString()).param("size", "30"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.totalElements").value(14));
    }

    @Test
    void internalAnalyticsBridgeRequiresSecretAndExcludesCustomerPii() throws Exception {
        seederService.seedDefaultCatalogue(false);
        User customer = userRepository.save(User.builder()
                .name("Private Shopper")
                .email("private-shopper@example.com")
                .passwordHash("hash")
                .role("ROLE_USER")
                .build());
        Product rice = productRepository.findBySku("BIQ-001").orElseThrow();

        Order order = Order.builder()
                .orderNumber("ORD-BRIDGE-001")
                .user(customer)
                .subtotal(rice.getPrice())
                .deliveryFee(new BigDecimal("40.00"))
                .discount(BigDecimal.ZERO)
                .totalAmount(rice.getPrice().add(new BigDecimal("40.00")))
                .currency("INR")
                .orderStatus(OrderStatus.CONFIRMED)
                .shippingAddress("Secret Home Address 42")
                .phone("9998887776")
                .build();
        order.getItems().add(OrderItem.builder()
                .order(order)
                .product(rice)
                .productNameSnapshot(rice.getName())
                .unitPriceSnapshot(rice.getPrice())
                .quantity(2)
                .lineTotal(rice.getPrice().multiply(BigDecimal.valueOf(2)))
                .build());
        orderRepository.save(order);

        // Unauthorized request -> 401
        mockMvc.perform(get("/api/internal/analytics/orders"))
                .andExpect(status().isUnauthorized());

        // Authorized request -> 200 and strictly pseudonymous (no email/phone/address)
        String body = mockMvc.perform(get("/api/internal/analytics/orders")
                        .header("X-Internal-Secret", "test-only-internal-service-secret-key"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.orders[0].pseudonymousCustomerId").value("app_user:" + customer.getId()))
                .andExpect(jsonPath("$.data.orders[0].items[0].sku").value("BIQ-001"))
                .andReturn().getResponse().getContentAsString();

        assertFalse(body.contains("private-shopper@example.com"));
        assertFalse(body.contains("9998887776"));
        assertFalse(body.contains("Secret Home Address 42"));
        assertFalse(body.contains("Private Shopper"));
    }
}
