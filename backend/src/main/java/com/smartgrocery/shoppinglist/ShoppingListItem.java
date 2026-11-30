package com.smartgrocery.shoppinglist;

import com.smartgrocery.product.Product;
import jakarta.persistence.*;
import lombok.*;

@Entity
@Table(name = "shopping_list_items",
       uniqueConstraints = {@UniqueConstraint(columnNames = {"shopping_list_id", "product_id"})})
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ShoppingListItem {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "shopping_list_id", nullable = false)
    private ShoppingList shoppingList;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "product_id", nullable = false)
    private Product product;

    @Column(nullable = false)
    @Builder.Default
    private Integer quantity = 1;
}
