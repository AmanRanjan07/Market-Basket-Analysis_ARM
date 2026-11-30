package com.smartgrocery.product;

import com.smartgrocery.common.ResourceNotFoundException;
import com.smartgrocery.product.dto.ProductDto;
import com.smartgrocery.review.ReviewRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class ProductService {

    private final ProductRepository productRepository;
    private final ReviewRepository reviewRepository;

    @Transactional(readOnly = true)
    public Page<ProductDto> searchProducts(Long categoryId, String search, BigDecimal minPrice, BigDecimal maxPrice, Pageable pageable) {
        Page<Product> products = productRepository.searchProducts(categoryId, search, minPrice, maxPrice, pageable);
        return products.map(this::mapToDto);
    }

    @Transactional(readOnly = true)
    public ProductDto getProductById(Long id) {
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Product not found with id: " + id));
        return mapToDto(product);
    }

    @Transactional(readOnly = true)
    public ProductDto getStorefrontProductById(Long id) {
        Product product = productRepository.findById(id)
                .filter(p -> Boolean.TRUE.equals(p.getActive()) && Boolean.TRUE.equals(p.getStorefrontVisible()))
                .orElseThrow(() -> new ResourceNotFoundException("Product not found with id: " + id));
        return mapToDto(product);
    }

    @Transactional(readOnly = true)
    public List<ProductDto> getProductsByIds(List<Long> ids) {
        return productRepository.findByIdIn(ids).stream()
                .filter(p -> Boolean.TRUE.equals(p.getActive()) && Boolean.TRUE.equals(p.getStorefrontVisible()))
                .map(this::mapToDto)
                .collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public ProductDto getActiveProductBySku(String sku) {
        if (sku == null || sku.isBlank()) {
            return null;
        }
        return productRepository.findBySku(sku.trim())
                .filter(p -> Boolean.TRUE.equals(p.getActive()) && Boolean.TRUE.equals(p.getStorefrontVisible()) && p.getStockQuantity() > 0)
                .map(this::mapToDto)
                .orElse(null);
    }

    @Transactional(readOnly = true)
    public List<String> getActiveSkus() {
        return productRepository.findAll().stream()
                .filter(p -> Boolean.TRUE.equals(p.getActive()) && Boolean.TRUE.equals(p.getStorefrontVisible()) && p.getStockQuantity() > 0 && p.getSku() != null)
                .map(Product::getSku)
                .sorted()
                .collect(Collectors.toList());
    }

    public ProductDto sanitizeForCustomer(ProductDto src) {
        if (src == null) return null;
        return ProductDto.builder()
                .id(src.getId())
                .sku(src.getSku())
                .name(src.getName())
                .slug(src.getSlug())
                .description(src.getDescription())
                .category(src.getCategory())
                .subcategory(src.getSubcategory())
                .brand(src.getBrand())
                .price(src.getPrice())
                // Strictly strip internal cost & wholesale provenance from storefront/AI responses
                .costPrice(null)
                .costPriceSource(null)
                .unit(src.getUnit())
                .packageQty(src.getPackageQty())
                .packageUnit(src.getPackageUnit())
                .stockQuantity(src.getStockQuantity())
                .imageUrl(src.getImageUrl())
                .active(src.getActive())
                .storefrontVisible(src.getStorefrontVisible())
                .provenance(src.getProvenance())
                .dietaryTags(src.getDietaryTags())
                .averageRating(src.getAverageRating())
                .reviewCount(src.getReviewCount())
                .createdAt(src.getCreatedAt())
                .updatedAt(src.getUpdatedAt())
                .build();
    }

    public ProductDto mapToDto(Product product) {
        Double avg = reviewRepository.getAverageRatingForProduct(product.getId());
        Integer count = reviewRepository.getReviewCountForProduct(product.getId());

        double roundedAvg = (avg != null) ? Math.round(avg * 10.0) / 10.0 : 0.0;

        return ProductDto.builder()
                .id(product.getId())
                .sku(product.getSku())
                .name(product.getName())
                .slug(product.getSlug())
                .description(product.getDescription())
                .category(product.getCategory())
                .subcategory(product.getSubcategory())
                .brand(product.getBrand())
                .price(product.getPrice())
                .costPrice(product.getCostPrice())
                .costPriceSource(product.getCostPriceSource())
                .unit(product.getUnit())
                .packageQty(product.getPackageQty())
                .packageUnit(product.getPackageUnit())
                .stockQuantity(product.getStockQuantity())
                .imageUrl(product.getImageUrl())
                .active(product.getActive())
                .storefrontVisible(product.getStorefrontVisible())
                .provenance(product.getProvenance())
                .dietaryTags(product.getDietaryTags())
                .averageRating(roundedAvg)
                .reviewCount(count != null ? count : 0)
                .createdAt(product.getCreatedAt())
                .updatedAt(product.getUpdatedAt())
                .build();
    }
}
