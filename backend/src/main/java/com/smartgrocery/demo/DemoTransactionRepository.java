package com.smartgrocery.demo;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface DemoTransactionRepository extends JpaRepository<DemoTransaction, Long> {
    Optional<DemoTransaction> findByUserIdAndIdempotencyKey(Long userId, String idempotencyKey);
    List<DemoTransaction> findByUserIdOrderByCreatedAtDesc(Long userId);
}
