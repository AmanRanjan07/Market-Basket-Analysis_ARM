package com.smartgrocery.shoppinglist.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;
import java.util.List;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ShoppingListDto {
    private Long id;
    private String name;
    private List<ShoppingListItemDto> items;
    private LocalDateTime createdAt;
}
