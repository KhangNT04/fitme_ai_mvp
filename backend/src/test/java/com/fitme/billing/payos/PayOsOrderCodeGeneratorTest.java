package com.fitme.billing.payos;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class PayOsOrderCodeGeneratorTest {

    @Test
    void detectsKnownDuplicatePhrases() {
        assertThat(PayOsOrderCodeGenerator.isDuplicateOrderMessage(
                "Không thể tạo link thanh toán PayOS: đơn thanh toán đã tồn tại")).isTrue();
        assertThat(PayOsOrderCodeGenerator.isDuplicateOrderMessage(
                "Payment order already exists")).isTrue();
        assertThat(PayOsOrderCodeGenerator.isDuplicateOrderMessage(
                "Order code already exist on merchant")).isTrue();
        assertThat(PayOsOrderCodeGenerator.isDuplicateOrderMessage(
                "ma don hang da ton tai")).isTrue();
    }

    @Test
    void rejectsUnrelatedMessages() {
        assertThat(PayOsOrderCodeGenerator.isDuplicateOrderMessage(null)).isFalse();
        assertThat(PayOsOrderCodeGenerator.isDuplicateOrderMessage("")).isFalse();
        assertThat(PayOsOrderCodeGenerator.isDuplicateOrderMessage(
                "A resource that existed previously was archived")).isFalse();
        assertThat(PayOsOrderCodeGenerator.isDuplicateOrderMessage(
                "Insufficient balance")).isFalse();
    }
}
