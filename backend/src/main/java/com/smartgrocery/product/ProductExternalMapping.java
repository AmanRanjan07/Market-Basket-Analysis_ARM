package com.smartgrocery.product;

import jakarta.persistence.*;
import lombok.*;
import org.hibernate.annotations.CreationTimestamp;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "product_external_mapping",
       uniqueConstraints = @UniqueConstraint(name = "uk_source_ext_product", columnNames = {"source_dataset", "external_product_id"}))
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ProductExternalMapping {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "source_dataset", nullable = false, length = 64)
    private String sourceDataset;

    @Column(name = "external_product_id", nullable = false, length = 100)
    private String externalProductId;

    @Column(name = "external_product_name", nullable = false, length = 255)
    private String externalProductName;

    @Column(name = "canonical_product_id", nullable = false, length = 120)
    private String canonicalProductId;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "product_id")
    private Product product;

    @Column(name = "mapping_method", nullable = false, length = 50)
    private String mappingMethod;

    @Column(nullable = false, precision = 5, scale = 4)
    @Builder.Default
    private BigDecimal confidence = BigDecimal.ZERO;

    @Column(nullable = false)
    @Builder.Default
    private Boolean verified = false;

    @Column(nullable = false, length = 100)
    private String provenance;

    @CreationTimestamp
    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;
}
