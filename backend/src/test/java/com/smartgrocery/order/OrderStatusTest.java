package com.smartgrocery.order;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class OrderStatusTest {

    @Test
    @DisplayName("PENDING_PAYMENT can transition to CONFIRMED, PAYMENT_FAILED, or CANCELLED")
    void testPendingPaymentTransitions() {
        assertTrue(OrderStatus.PENDING_PAYMENT.canTransitionTo(OrderStatus.CONFIRMED));
        assertTrue(OrderStatus.PENDING_PAYMENT.canTransitionTo(OrderStatus.PAYMENT_FAILED));
        assertTrue(OrderStatus.PENDING_PAYMENT.canTransitionTo(OrderStatus.CANCELLED));
        assertFalse(OrderStatus.PENDING_PAYMENT.canTransitionTo(OrderStatus.SHIPPED));
        assertFalse(OrderStatus.PENDING_PAYMENT.canTransitionTo(OrderStatus.DELIVERED));
    }

    @Test
    @DisplayName("CONFIRMED can transition to PROCESSING or CANCELLED")
    void testConfirmedTransitions() {
        assertTrue(OrderStatus.CONFIRMED.canTransitionTo(OrderStatus.PROCESSING));
        assertTrue(OrderStatus.CONFIRMED.canTransitionTo(OrderStatus.CANCELLED));
        assertFalse(OrderStatus.CONFIRMED.canTransitionTo(OrderStatus.SHIPPED));
        assertFalse(OrderStatus.CONFIRMED.canTransitionTo(OrderStatus.DELIVERED));
    }

    @Test
    @DisplayName("PROCESSING can transition to SHIPPED or CANCELLED")
    void testProcessingTransitions() {
        assertTrue(OrderStatus.PROCESSING.canTransitionTo(OrderStatus.SHIPPED));
        assertTrue(OrderStatus.PROCESSING.canTransitionTo(OrderStatus.CANCELLED));
        assertFalse(OrderStatus.PROCESSING.canTransitionTo(OrderStatus.DELIVERED));
    }

    @Test
    @DisplayName("SHIPPED can only transition to DELIVERED")
    void testShippedTransitions() {
        assertTrue(OrderStatus.SHIPPED.canTransitionTo(OrderStatus.DELIVERED));
        assertFalse(OrderStatus.SHIPPED.canTransitionTo(OrderStatus.CANCELLED));
        assertFalse(OrderStatus.SHIPPED.canTransitionTo(OrderStatus.PROCESSING));
    }

    @Test
    @DisplayName("Terminal states DELIVERED, CANCELLED, PAYMENT_FAILED cannot transition further")
    void testTerminalStates() {
        assertFalse(OrderStatus.DELIVERED.canTransitionTo(OrderStatus.CANCELLED));
        assertFalse(OrderStatus.CANCELLED.canTransitionTo(OrderStatus.PROCESSING));
        assertFalse(OrderStatus.PAYMENT_FAILED.canTransitionTo(OrderStatus.CONFIRMED));
    }

    @Test
    @DisplayName("Transitioning to the same status is always allowed (idempotent)")
    void testSelfTransition() {
        for (OrderStatus status : OrderStatus.values()) {
            assertTrue(status.canTransitionTo(status));
        }
    }
}
