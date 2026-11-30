package com.smartgrocery.shoppinglist.dto;

import com.smartgrocery.product.dto.ProductDto;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ShoppingListItemDto {
    private Long id;
    private ProductDto product;
    private Integer quantity;
}
