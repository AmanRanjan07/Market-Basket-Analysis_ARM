package com.smartgrocery.shoppinglist.dto;

import jakarta.validation.constraints.NotBlank;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class CreateShoppingListRequest {
    @NotBlank(message = "List name is required")
    private String name;
}
