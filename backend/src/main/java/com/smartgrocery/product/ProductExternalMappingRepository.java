package com.smartgrocery.product;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface ProductExternalMappingRepository extends JpaRepository<ProductExternalMapping, Long> {
    Optional<ProductExternalMapping> findBySourceDatasetAndExternalProductId(String sourceDataset, String externalProductId);
    List<ProductExternalMapping> findBySourceDataset(String sourceDataset);
}
