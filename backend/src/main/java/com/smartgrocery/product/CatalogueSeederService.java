package com.smartgrocery.product;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.smartgrocery.category.Category;
import com.smartgrocery.category.CategoryRepository;
import lombok.*;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.io.Resource;
import org.springframework.core.io.ResourceLoader;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.InputStream;
import java.math.BigDecimal;
import java.util.*;

/**
 * Idempotent, dry-run-capable seeder for BasketIQ's Indian supermarket catalogue
 * and explicit external product identity mappings.
 * Preserves legacy historical products (id 1..30) and existing product stock on re-runs.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class CatalogueSeederService {

    private static final String DEFAULT_CATALOGUE_LOCATION = "classpath:catalogue/basketiq_catalogue_v1.json";

    private final CategoryRepository categoryRepository;
    private final ProductRepository productRepository;
    private final ProductExternalMappingRepository mappingRepository;
    private final ResourceLoader resourceLoader;
    private final ObjectMapper objectMapper = new ObjectMapper();

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class SeedReport {
        private boolean dryRun;
        private int categoriesInserted;
        private int categoriesUpdated;
        private int categoriesSkipped;
        private int productsInserted;
        private int productsUpdated;
        private int productsSkipped;
        private int productsRejected;
        private int mappingsCreated;
        @Builder.Default
        private List<String> errors = new ArrayList<>();
    }

    @Transactional
    public SeedReport seedDefaultCatalogue(boolean dryRun) {
        Resource resource = resourceLoader.getResource(DEFAULT_CATALOGUE_LOCATION);
        try (InputStream is = resource.getInputStream()) {
            return seedFromStream(is, dryRun);
        } catch (Exception e) {
            throw new IllegalStateException("Failed to load BasketIQ catalogue seed resource: " + e.getMessage(), e);
        }
    }

    @Transactional
    public SeedReport seedFromStream(InputStream inputStream, boolean dryRun) throws Exception {
        JsonNode root = objectMapper.readTree(inputStream);
        SeedReport report = SeedReport.builder().dryRun(dryRun).build();

        Map<String, Category> categoryBySlug = new HashMap<>();

        // 1. Seed / reconcile the 10 active supermarket categories
        JsonNode categoriesNode = root.path("categories");
        if (categoriesNode.isArray()) {
            for (JsonNode catNode : categoriesNode) {
                String slug = textOrNull(catNode, "slug");
                String name = textOrNull(catNode, "name");
                if (isBlank(slug) || isBlank(name)) {
                    report.getErrors().add("Skipped invalid category missing slug or name");
                    continue;
                }

                Optional<Category> existingOpt = categoryRepository.findBySlug(slug)
                        .or(() -> categoryRepository.findByNameIgnoreCase(name));

                String desc = textOrNull(catNode, "description");
                String icon = textOrNull(catNode, "icon");
                String imageUrl = textOrNull(catNode, "imageUrl");
                int displayOrder = catNode.path("displayOrder").asInt(100);
                boolean active = catNode.path("active").asBoolean(true);

                if (existingOpt.isEmpty()) {
                    Category newCat = Category.builder()
                            .slug(slug)
                            .name(name)
                            .description(desc)
                            .icon(icon)
                            .imageUrl(imageUrl)
                            .displayOrder(displayOrder)
                            .active(active)
                            .build();
                    if (!dryRun) {
                        newCat = categoryRepository.save(newCat);
                    }
                    categoryBySlug.put(slug, newCat);
                    report.setCategoriesInserted(report.getCategoriesInserted() + 1);
                } else {
                    Category existing = existingOpt.get();
                    boolean changed = !Objects.equals(existing.getSlug(), slug)
                            || !Objects.equals(existing.getName(), name)
                            || !Objects.equals(existing.getDescription(), desc)
                            || !Objects.equals(existing.getIcon(), icon)
                            || !Objects.equals(existing.getImageUrl(), imageUrl)
                            || !Objects.equals(existing.getDisplayOrder(), displayOrder)
                            || !Objects.equals(existing.getActive(), active);

                    if (changed) {
                        if (!dryRun) {
                            existing.setSlug(slug);
                            existing.setName(name);
                            existing.setDescription(desc);
                            existing.setIcon(icon);
                            existing.setImageUrl(imageUrl);
                            existing.setDisplayOrder(displayOrder);
                            existing.setActive(active);
                            existing = categoryRepository.save(existing);
                        }
                        report.setCategoriesUpdated(report.getCategoriesUpdated() + 1);
                    } else {
                        report.setCategoriesSkipped(report.getCategoriesSkipped() + 1);
                    }
                    categoryBySlug.put(slug, existing);
                }
            }
        }

        // 2. Seed / reconcile BasketIQ supermarket SKUs
        JsonNode productsNode = root.path("products");
        if (productsNode.isArray()) {
            for (JsonNode prodNode : productsNode) {
                String sku = textOrNull(prodNode, "sku");
                String name = textOrNull(prodNode, "name");
                String catSlug = textOrNull(prodNode, "categorySlug");
                String unit = textOrNull(prodNode, "unit");

                BigDecimal price = decimalOrNull(prodNode, "price");
                BigDecimal costPrice = decimalOrNull(prodNode, "costPrice");
                BigDecimal packageQty = decimalOrNull(prodNode, "packageQty");
                int stock = prodNode.path("stockQuantity").asInt(-1);

                if (isBlank(sku) || isBlank(name) || isBlank(catSlug) || isBlank(unit)
                        || price == null || price.compareTo(BigDecimal.ZERO) <= 0
                        || (costPrice != null && costPrice.compareTo(BigDecimal.ZERO) <= 0)
                        || stock < 0) {
                    report.setProductsRejected(report.getProductsRejected() + 1);
                    report.getErrors().add("Rejected invalid product entry sku=" + sku);
                    continue;
                }

                Category category = categoryBySlug.get(catSlug);
                if (category == null) {
                    report.setProductsRejected(report.getProductsRejected() + 1);
                    report.getErrors().add("Rejected product sku=" + sku + " unknown categorySlug=" + catSlug);
                    continue;
                }

                String slug = textOrNull(prodNode, "slug");
                String subcat = textOrNull(prodNode, "subcategory");
                String brand = textOrNull(prodNode, "brand");
                String desc = textOrNull(prodNode, "description");
                String packageUnit = textOrNull(prodNode, "packageUnit");
                String costSource = textOrNull(prodNode, "costPriceSource");
                String imageUrl = textOrNull(prodNode, "imageUrl");
                String provenance = Optional.ofNullable(textOrNull(prodNode, "provenance")).orElse("BASKETIQ_DEMO");
                String dietaryTags = textOrNull(prodNode, "dietaryTags");
                boolean active = prodNode.path("active").asBoolean(true);
                boolean storefrontVisible = prodNode.path("storefrontVisible").asBoolean(true);

                Optional<Product> existingOpt = productRepository.findBySku(sku);
                if (existingOpt.isEmpty()) {
                    Product created = Product.builder()
                            .sku(sku)
                            .name(name)
                            .slug(slug)
                            .description(desc)
                            .category(category)
                            .subcategory(subcat)
                            .brand(brand)
                            .price(price)
                            .costPrice(costPrice)
                            .costPriceSource(costSource)
                            .unit(unit)
                            .packageQty(packageQty)
                            .packageUnit(packageUnit)
                            .stockQuantity(stock)
                            .imageUrl(imageUrl)
                            .active(active)
                            .storefrontVisible(storefrontVisible)
                            .provenance(provenance)
                            .dietaryTags(dietaryTags)
                            .build();
                    if (!dryRun) {
                        created = productRepository.save(created);
                        ensureMappingIfAbsent("basketiq_synthetic", sku, name,
                                "basketiq:" + sku, created, "EXACT_SKU",
                                BigDecimal.ONE, true, "BasketIQ Demo Catalogue Seeder", report);
                    } else {
                        report.setMappingsCreated(report.getMappingsCreated() + 1);
                    }
                    report.setProductsInserted(report.getProductsInserted() + 1);
                } else {
                    Product existing = existingOpt.get();
                    if ("LEGACY_SEED".equals(existing.getProvenance())) {
                        report.setProductsSkipped(report.getProductsSkipped() + 1);
                        continue;
                    }
                    boolean changed = !Objects.equals(existing.getName(), name)
                            || !Objects.equals(existing.getSlug(), slug)
                            || !Objects.equals(existing.getDescription(), desc)
                            || !Objects.equals(existing.getSubcategory(), subcat)
                            || !Objects.equals(existing.getBrand(), brand)
                            || (existing.getPrice() == null || existing.getPrice().compareTo(price) != 0)
                            || !Objects.equals(existing.getUnit(), unit)
                            || !Objects.equals(existing.getImageUrl(), imageUrl)
                            || !Objects.equals(existing.getDietaryTags(), dietaryTags)
                            || !Objects.equals(existing.getStorefrontVisible(), storefrontVisible);

                    if (changed) {
                        if (!dryRun) {
                            existing.setName(name);
                            existing.setSlug(slug);
                            existing.setDescription(desc);
                            existing.setCategory(category);
                            existing.setSubcategory(subcat);
                            existing.setBrand(brand);
                            existing.setPrice(price);
                            existing.setCostPrice(costPrice);
                            existing.setCostPriceSource(costSource);
                            existing.setUnit(unit);
                            existing.setPackageQty(packageQty);
                            existing.setPackageUnit(packageUnit);
                            existing.setImageUrl(imageUrl);
                            existing.setDietaryTags(dietaryTags);
                            existing.setStorefrontVisible(storefrontVisible);
                            // Preserve existing stockQuantity on re-runs
                            existing = productRepository.save(existing);
                            ensureMappingIfAbsent("basketiq_synthetic", sku, name,
                                    "basketiq:" + sku, existing, "EXACT_SKU",
                                    BigDecimal.ONE, true, "BasketIQ Demo Catalogue Seeder", report);
                        }
                        report.setProductsUpdated(report.getProductsUpdated() + 1);
                    } else {
                        if (!dryRun) {
                            ensureMappingIfAbsent("basketiq_synthetic", sku, name,
                                    "basketiq:" + sku, existing, "EXACT_SKU",
                                    BigDecimal.ONE, true, "BasketIQ Demo Catalogue Seeder", report);
                        }
                        report.setProductsSkipped(report.getProductsSkipped() + 1);
                    }
                }
            }
        }

        // 3. Seed legacy identity mappings for preserved historical DB records (1..30) without altering those rows
        if (!dryRun) {
            seedLegacyAlignmentMappings(report);
        }

        log.info("BasketIQ Catalogue Seeder completed (dryRun={}): inserted={}, updated={}, skipped={}, rejected={}, mappingsCreated={}",
                dryRun, report.getProductsInserted(), report.getProductsUpdated(),
                report.getProductsSkipped(), report.getProductsRejected(), report.getMappingsCreated());
        return report;
    }

    private void seedLegacyAlignmentMappings(SeedReport report) {
        List<Product> legacyProducts = productRepository.findAll().stream()
                .filter(p -> "LEGACY_SEED".equals(p.getProvenance()) && p.getId() != null && p.getId() <= 30)
                .toList();
        for (Product legacy : legacyProducts) {
            String extId = String.valueOf(legacy.getId());
            ensureMappingIfAbsent(
                    "instacart_legacy",
                    extId,
                    legacy.getName(),
                    "legacy_instacart:" + extId,
                    legacy,
                    "VERIFIED_SEED_ALIGNMENT",
                    BigDecimal.ONE,
                    true,
                    "Preserved V2 legacy seed alignment (distinct from BIQ-* SKUs)",
                    report
            );
        }
    }

    private void ensureMappingIfAbsent(
            String sourceDataset,
            String externalProductId,
            String externalName,
            String canonicalProductId,
            Product product,
            String method,
            BigDecimal confidence,
            boolean verified,
            String provenance,
            SeedReport report
    ) {
        if (mappingRepository.findBySourceDatasetAndExternalProductId(sourceDataset, externalProductId).isPresent()) {
            return;
        }
        mappingRepository.save(ProductExternalMapping.builder()
                .sourceDataset(sourceDataset)
                .externalProductId(externalProductId)
                .externalProductName(externalName)
                .canonicalProductId(canonicalProductId)
                .product(product)
                .mappingMethod(method)
                .confidence(confidence)
                .verified(verified)
                .provenance(provenance)
                .build());
        report.setMappingsCreated(report.getMappingsCreated() + 1);
    }

    private String textOrNull(JsonNode node, String field) {
        JsonNode child = node.get(field);
        if (child == null || child.isNull()) return null;
        String val = child.asText();
        return val == null || val.isBlank() ? null : val.trim();
    }

    private BigDecimal decimalOrNull(JsonNode node, String field) {
        JsonNode child = node.get(field);
        if (child == null || child.isNull() || !child.isNumber()) return null;
        return child.decimalValue();
    }

    private boolean isBlank(String s) {
        return s == null || s.isBlank();
    }
}
