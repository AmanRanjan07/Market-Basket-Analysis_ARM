package com.smartgrocery.demo;

import com.smartgrocery.user.User;
import jakarta.persistence.*;
import lombok.*;
import org.hibernate.annotations.CreationTimestamp;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * Isolated payment-free demonstration transaction record for Phase 14.4.
 * Stored separately from production Order and Payment tables; never mutates real stock or financial records.
 */
@Entity
@Table(name = "demo_transactions")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class DemoTransaction {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "demo_number", nullable = false, unique = true, length = 64)
    private String demoNumber;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id", nullable = false)
    private User user;

    @Column(name = "demo_profile_key", length = 32)
    private String demoProfileKey;

    @Column(name = "idempotency_key", nullable = false, length = 128)
    private String idempotencyKey;

    @Column(name = "total_amount", nullable = false, precision = 10, scale = 2)
    private BigDecimal totalAmount;

    @Column(nullable = false, length = 32)
    @Builder.Default
    private String status = "DEMO_SIMULATED";

    @OneToMany(mappedBy = "demoTransaction", cascade = CascadeType.ALL, orphanRemoval = true)
    @Builder.Default
    private List<DemoTransactionItem> items = new ArrayList<>();

    @CreationTimestamp
    @Column(name = "created_at", updatable = false)
    private LocalDateTime createdAt;
}
