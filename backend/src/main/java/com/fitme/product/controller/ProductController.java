package com.fitme.product.controller;

import com.fitme.analytics.service.AnalyticsService;
import com.fitme.common.dto.ApiResponse;
import com.fitme.common.dto.PageResult;
import com.fitme.common.enums.FitPreference;
import com.fitme.product.dto.ProductResponse;
import com.fitme.product.service.ProductService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/products")
@RequiredArgsConstructor
public class ProductController {

    private final ProductService productService;
    private final AnalyticsService analyticsService;

    /**
     * Public catalog. With {@code brandId}, returns a {@link PageResult} ({@code page}/{@code pageSize},
     * default 0/24, max 50). Without {@code brandId}, returns a flat list (Discover + {@code limitPerBrand}).
     * Use {@code pageSize} for pagination — garment filter stays on {@code size}/{@code sizeLabel}.
     */
    @GetMapping
    public ApiResponse<?> list(
            @RequestParam(required = false) UUID brandId,
            @RequestParam(required = false) String category,
            @RequestParam(required = false) BigDecimal priceMin,
            @RequestParam(required = false) BigDecimal priceMax,
            @RequestParam(required = false) String style,
            @RequestParam(required = false) String occasion,
            @RequestParam(required = false) String color,
            @RequestParam(required = false) FitPreference fitType,
            @RequestParam(required = false) String sizeLabel,
            @RequestParam(required = false) String size,
            @RequestParam(required = false) String search,
            @RequestParam(required = false, defaultValue = "false") boolean aiTryOnEligible,
            @RequestParam(required = false) Integer limitPerBrand,
            @RequestParam(required = false, defaultValue = "0") int page,
            @RequestParam(required = false, defaultValue = "24") int pageSize) {
        ProductService.ProductFilter filter = new ProductService.ProductFilter();
        filter.setBrandId(brandId);
        filter.setCategory(category);
        filter.setPriceMin(priceMin);
        filter.setPriceMax(priceMax);
        filter.setStyle(style);
        filter.setOccasion(occasion);
        filter.setColor(color);
        filter.setFitType(fitType);
        // Prefer sizeLabel. Ignore bare "size" values that look like page sizes (e.g. size=20).
        String garmentSize = sizeLabel;
        if (garmentSize == null || garmentSize.isBlank()) {
            garmentSize = sanitizeGarmentSizeParam(size);
        }
        filter.setSize(garmentSize);
        filter.setSearch(search);
        filter.setAiTryOnEligible(aiTryOnEligible);
        // Discover preview: newest N per brand; omit on brand pages for the full catalog.
        if (limitPerBrand != null && limitPerBrand > 0) {
            filter.setLimitPerBrand(Math.min(limitPerBrand, 50));
        }
        if (brandId != null) {
            return ApiResponse.ok(productService.listPublicProductsPaged(filter, page, pageSize));
        }
        return ApiResponse.ok(productService.listPublicProducts(filter));
    }

    /** Treat numeric page-size lookalikes as absent so /products?size=20 does not empty the catalog. */
    private static String sanitizeGarmentSizeParam(String size) {
        if (size == null || size.isBlank()) {
            return null;
        }
        String trimmed = size.trim();
        if (trimmed.matches("(?i)^(10|20|25|50|100|200)$")) {
            return null;
        }
        return trimmed;
    }

    @GetMapping("/{id}")
    public ApiResponse<ProductResponse> get(@PathVariable UUID id) {
        return ApiResponse.ok(productService.getPublicProduct(id));
    }

    /** Called once by the product detail page; feeds brand views and click-through rate. */
    @PostMapping("/{id}/view")
    public ApiResponse<Void> view(@PathVariable UUID id) {
        analyticsService.recordProductView(id);
        return ApiResponse.ok(null);
    }

    @GetMapping("/{id}/similar")
    public ApiResponse<List<ProductResponse>> similar(@PathVariable UUID id) {
        return ApiResponse.ok(productService.getSimilarProducts(id));
    }
}
