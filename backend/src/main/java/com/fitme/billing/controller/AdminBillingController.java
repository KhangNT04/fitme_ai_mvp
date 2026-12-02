package com.fitme.billing.controller;

import com.fitme.billing.dto.BillingPlanDto;
import com.fitme.billing.dto.BillingPlanRequest;
import com.fitme.billing.dto.BillingReconcileRowDto;
import com.fitme.billing.dto.CommerceOrderRowDto;
import com.fitme.billing.dto.CommerceOverviewDto;
import com.fitme.billing.dto.CommerceSubscriptionRowDto;
import com.fitme.billing.service.BillingCommerceService;
import com.fitme.billing.service.BillingPlanService;
import com.fitme.billing.service.BillingReconcileService;
import com.fitme.common.dto.ApiResponse;
import com.fitme.common.enums.PlanAudience;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/admin/billing")
@RequiredArgsConstructor
@PreAuthorize("hasRole('ADMIN')")
public class AdminBillingController {

    private final BillingPlanService billingPlanService;
    private final BillingReconcileService billingReconcileService;
    private final BillingCommerceService billingCommerceService;

    @GetMapping("/reconcile")
    public ApiResponse<List<BillingReconcileRowDto>> reconcile(@RequestParam(defaultValue = "7") int days) {
        return ApiResponse.ok(billingReconcileService.reconcile(days));
    }

    @GetMapping("/commerce/overview")
    public ApiResponse<CommerceOverviewDto> commerceOverview(@RequestParam(defaultValue = "30") int days) {
        return ApiResponse.ok(billingCommerceService.overview(days));
    }

    @GetMapping("/commerce/orders")
    public ApiResponse<List<CommerceOrderRowDto>> commerceOrders(
            @RequestParam(defaultValue = "30") int days,
            @RequestParam(required = false) String audience,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String q) {
        return ApiResponse.ok(billingCommerceService.orders(days, audience, status, q));
    }

    @GetMapping("/commerce/orders/export")
    public ResponseEntity<byte[]> exportCommerceOrders(
            @RequestParam(defaultValue = "30") int days,
            @RequestParam(required = false) String audience,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String q) {
        byte[] csv = billingCommerceService.ordersCsv(days, audience, status, q);
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"fitme-commerce-orders.csv\"")
                .contentType(new MediaType("text", "csv", java.nio.charset.StandardCharsets.UTF_8))
                .body(csv);
    }

    @GetMapping("/commerce/subscriptions")
    public ApiResponse<List<CommerceSubscriptionRowDto>> commerceSubscriptions(
            @RequestParam(required = false) String audience) {
        return ApiResponse.ok(billingCommerceService.subscriptions(audience));
    }

    @PostMapping("/commerce/orders/{orderType}/{orderId}/activate")
    public ApiResponse<CommerceOrderRowDto> activateOrder(@PathVariable String orderType,
                                                          @PathVariable UUID orderId) {
        return ApiResponse.ok(billingCommerceService.activate(orderType, orderId));
    }

    @GetMapping("/plans")
    public ApiResponse<List<BillingPlanDto>> listPlans(@RequestParam(required = false) PlanAudience audience) {
        return ApiResponse.ok(billingPlanService.listAll(audience));
    }

    @GetMapping("/plans/{id}")
    public ApiResponse<BillingPlanDto> getPlan(@PathVariable UUID id) {
        return ApiResponse.ok(billingPlanService.get(id));
    }

    @PostMapping("/plans")
    public ApiResponse<BillingPlanDto> createPlan(@Valid @RequestBody BillingPlanRequest request) {
        return ApiResponse.ok(billingPlanService.create(request));
    }

    @PutMapping("/plans/{id}")
    public ApiResponse<BillingPlanDto> updatePlan(@PathVariable UUID id,
                                                  @Valid @RequestBody BillingPlanRequest request) {
        return ApiResponse.ok(billingPlanService.update(id, request));
    }

    @DeleteMapping("/plans/{id}")
    public ApiResponse<Void> deletePlan(@PathVariable UUID id) {
        billingPlanService.delete(id);
        return ApiResponse.ok(null);
    }
}
