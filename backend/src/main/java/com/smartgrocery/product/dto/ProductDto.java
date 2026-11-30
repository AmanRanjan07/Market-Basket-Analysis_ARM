package com.smartgrocery.product.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.smartgrocery.category.Category;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ProductDto {
    private Long id;
    private String sku;
    private String name;
    private String slug;
    private String description;
    private Category category;
    private String subcategory;
    private String brand;
    private BigDecimal price;
    @JsonInclude(JsonInclude.Include.NON_NULL)
    private BigDecimal costPrice;
    @JsonInclude(JsonInclude.Include.NON_NULL)
    private String costPriceSource;
    private String unit;
    private BigDecimal packageQty;
    private String packageUnit;
    private Integer stockQuantity;
    private String imageUrl;
    private Boolean active;
    private Boolean storefrontVisible;
    private String provenance;
    private String dietaryTags;
    private Double averageRating;
    private Integer reviewCount;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
}
