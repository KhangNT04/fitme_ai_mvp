package com.fitme.product.service;

import com.fitme.brand.entity.Brand;
import com.fitme.brand.repository.BrandRepository;
import com.fitme.brandplus.service.BrandPlusService;
import com.fitme.common.dto.PageResult;
import com.fitme.common.enums.BrandStatus;
import com.fitme.common.enums.ProductStatus;
import com.fitme.common.exception.BusinessException;
import com.fitme.common.exception.ConflictException;
import com.fitme.common.util.UrlValidator;
import com.fitme.common.exception.NotFoundException;
import com.fitme.common.security.RequestContext;
import com.fitme.preference.service.BrandPreferenceService;
import com.fitme.product.dto.*;
import com.fitme.product.entity.Product;
import com.fitme.product.entity.ProductImage;
import com.fitme.product.entity.ProductTag;
import com.fitme.product.entity.ProductVariant;
import com.fitme.product.entity.SizeChart;
import com.fitme.product.repository.*;
import com.fitme.product.util.ProductCategoryGroups;
import com.fitme.settings.service.SystemSettingsService;
import com.fitme.storage.StoredMediaPaths;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.net.URI;
import java.util.*;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class ProductService {

    private final ProductRepository productRepository;
    private final ProductImageRepository imageRepository;
    private final ProductVariantRepository variantRepository;
    private final ProductTagRepository tagRepository;
    private final SizeChartRepository sizeChartRepository;
    private final BrandRepository brandRepository;
    private final ProductEligibilityService eligibilityService;
    private final BrandPlusService brandPlusService;
    private final SystemSettingsService settingsService;
    private final BrandPreferenceService brandPreferenceService;

    public List<ProductResponse> listPublicProducts(ProductFilter filter) {
        MatchedCatalog matched = matchPublicCatalog(filter);
        return toPublicResponses(matched, matched.products());
    }

    /**
     * Brand catalog pagination (CAT-DIS-06). Slice after filters; related data loaded only for the page.
     * {@code page} is 0-based; {@code pageSize} capped at 50 (default callers should use 24).
     */
    public PageResult<ProductResponse> listPublicProductsPaged(ProductFilter filter, int page, int pageSize) {
        MatchedCatalog matched = matchPublicCatalog(filter);
        int safePage = Math.max(0, page);
        int safeSize = Math.min(Math.max(1, pageSize), 50);
        long total = matched.products().size();
        int from = safePage * safeSize;
        if (from >= matched.products().size()) {
            return new PageResult<>(List.of(), safePage, safeSize, total);
        }
        List<Product> pageProducts = matched.products().subList(from, Math.min(from + safeSize, matched.products().size()));
        return new PageResult<>(toPublicResponses(matched, pageProducts), safePage, safeSize, total);
    }

    private MatchedCatalog matchPublicCatalog(ProductFilter filter) {
        List<Product> active = productRepository.findByStatus(ProductStatus.ACTIVE);
        Map<UUID, Brand> brands = brandsOf(active);
        List<Product> listed = active.stream().filter(p -> isApproved(brands.get(p.getBrandId()))).toList();

        List<Product> matched;
        if (needsVariantOrTagFilter(filter)) {
            Related forFilter = loadRelatedForFilter(listed, brands);
            matched = listed.stream().filter(p -> matchesFilter(p, filter, forFilter)).toList();
        } else {
            matched = listed.stream().filter(p -> matchesFilter(p, filter, emptyRelated(brands))).toList();
        }

        Map<UUID, Integer> brandTotals = null;
        Integer limitPerBrand = filter != null ? filter.getLimitPerBrand() : null;
        if (limitPerBrand != null && limitPerBrand > 0) {
            brandTotals = matched.stream()
                    .collect(Collectors.groupingBy(Product::getBrandId, Collectors.collectingAndThen(Collectors.counting(), Long::intValue)));
            matched = limitNewestPerBrand(matched, limitPerBrand);
        }

        boolean preview = limitPerBrand != null && limitPerBrand > 0;
        return new MatchedCatalog(matched, brands, brandTotals, preview);
    }

    private List<ProductResponse> toPublicResponses(MatchedCatalog matched, List<Product> products) {
        Set<UUID> plusBrandIds = brandPlusService.activePlusBrandIds();
        Related related = matched.preview()
                ? loadRelatedForPreview(products, matched.brands())
                : loadRelated(products, matched.brands());
        Map<UUID, Integer> totals = matched.brandTotals();
        return products.stream()
                .map(p -> toResponse(
                        p,
                        plusBrandIds.contains(p.getBrandId()),
                        related,
                        totals != null ? totals.get(p.getBrandId()) : null,
                        matched.preview()))
                .toList();
    }

    private record MatchedCatalog(
            List<Product> products,
            Map<UUID, Brand> brands,
            Map<UUID, Integer> brandTotals,
            boolean preview) {}

    public ProductResponse getPublicProduct(UUID id) {
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new NotFoundException("Sản phẩm không tồn tại"));
        if (product.getStatus() != ProductStatus.ACTIVE || !isBrandApproved(product.getBrandId())) {
            throw new NotFoundException("Sản phẩm không khả dụng");
        }
        return toResponse(product);
    }

    /**
     * Same category group; Brand Plus products come first unless the admin turned the Plus boost off.
     * Premium users in FAVORITES_ONLY mode only see their favorite brands.
     */
    public List<ProductResponse> getSimilarProducts(UUID id) {
        Product product = productRepository.findById(id)
                .orElseThrow(() -> new NotFoundException("Sản phẩm không tồn tại"));
        Set<UUID> plusBrandIds = brandPlusService.activePlusBrandIds();
        boolean prioritizePlus = settingsService.recommendationPlusBoost() > 0;
        Comparator<Product> plusFirst = Comparator.comparing(
                (Product p) -> prioritizePlus && plusBrandIds.contains(p.getBrandId()));
        BrandPreferenceService.ScoringPreference favorites =
                brandPreferenceService.forScoring(RequestContext.getCurrentUserId().orElse(null));
        List<Product> active = productRepository.findByStatus(ProductStatus.ACTIVE);
        Map<UUID, Brand> brands = brandsOf(active);
        List<Product> similar = active.stream()
                .filter(p -> !p.getId().equals(id))
                .filter(p -> favorites.allows(p.getBrandId()))
                .filter(p -> isApproved(brands.get(p.getBrandId())))
                .filter(p -> ProductCategoryGroups.sameGroup(p.getCategory(), product.getCategory()))
                .sorted(plusFirst.reversed())
                .limit(8)
                .toList();
        return toResponses(similar, plusBrandIds);
    }

    public List<ProductResponse> listBrandProducts(UUID brandId) {
        Set<UUID> plusBrandIds = brandPlusService.isPlusActive(brandId) ? Set.of(brandId) : Set.of();
        return toResponses(productRepository.findByBrandId(brandId), plusBrandIds);
    }

    public ProductResponse getBrandProduct(UUID brandId, UUID productId) {
        Product product = getOwnedProduct(brandId, productId);
        return toResponse(product);
    }

    @Transactional
    public ProductResponse createProduct(UUID brandId, CreateProductRequest request) {
        requireValidPurchaseUrl(request.getPurchaseUrl());
        requireValidImageUrls(request.getImages());
        Product product = Product.builder()
                .brandId(brandId)
                .name(request.getName())
                .description(request.getDescription())
                .category(request.getCategory())
                .price(request.getPrice())
                .material(request.getMaterial())
                .fitType(request.getFitType())
                .purchaseUrl(request.getPurchaseUrl())
                .purchaseChannel(request.getPurchaseChannel())
                .stockStatus(request.getStockStatus() != null ? request.getStockStatus() : com.fitme.common.enums.StockStatus.IN_STOCK)
                .status(ProductStatus.DRAFT)
                .build();
        product = productRepository.save(product);
        saveRelated(product.getId(), request);
        updateAiEligibility(product);
        return toResponse(productRepository.findById(product.getId()).orElseThrow());
    }

    /**
     * A live (ACTIVE) product whose buy link, photo set or try-on photo changes goes back to PENDING_REVIEW,
     * since those are what moderation checks. Text, price, stock and variant edits keep it live.
     */
    @Transactional
    public ProductResponse updateProduct(UUID brandId, UUID productId, CreateProductRequest request) {
        Product product = getOwnedProduct(brandId, productId);
        requireValidPurchaseUrl(request.getPurchaseUrl());
        requireValidImageUrls(request.getImages());
        boolean wasLive = product.getStatus() == ProductStatus.ACTIVE;
        String previousPurchaseUrl = product.getPurchaseUrl();
        MediaSnapshot previousMedia = mediaSnapshot(productId);
        product.setName(request.getName());
        product.setDescription(request.getDescription());
        product.setCategory(request.getCategory());
        product.setPrice(request.getPrice());
        product.setMaterial(request.getMaterial());
        product.setFitType(request.getFitType());
        product.setPurchaseUrl(request.getPurchaseUrl());
        product.setPurchaseChannel(request.getPurchaseChannel());
        if (request.getStockStatus() != null) {
            product.setStockStatus(request.getStockStatus());
        }
        product.setCatalogManaged(false);
        productRepository.save(product);
        imageRepository.findByProductIdOrderBySortOrderAsc(productId).forEach(imageRepository::delete);
        tagRepository.findByProductId(productId).stream()
                .filter(tag -> !isSystemTag(tag.getTagType()))
                .forEach(tagRepository::delete);
        sizeChartRepository.findByProductId(productId).forEach(sizeChartRepository::delete);
        // Hibernate flushes inserts before deletes; the one-TRY_ON-per-product index needs the deletes first.
        imageRepository.flush();
        saveImagesTagsAndSizeCharts(productId, request);
        if (request.getVariants() != null) {
            syncVariants(productId, request.getVariants());
        }
        if (wasLive && (!sameUrl(previousPurchaseUrl, request.getPurchaseUrl())
                || previousMedia.changedTo(mediaSnapshot(productId)))) {
            product.setStatus(ProductStatus.PENDING_REVIEW);
        }
        updateAiEligibility(product);
        return toResponse(product);
    }

    /** Photo URLs (order-insensitive), the one used for AI try-on, and the first photo. */
    private record MediaSnapshot(List<String> imageUrls, String tryOnUrl, String firstUrl) {

        /**
         * A product saved without a try-on photo gets its first photo as try-on on the next edit;
         * that default alone is not a change.
         */
        boolean changedTo(MediaSnapshot next) {
            if (!imageUrls.equals(next.imageUrls)) {
                return true;
            }
            String previousTryOn = tryOnUrl != null ? tryOnUrl : firstUrl;
            return next.tryOnUrl != null && !next.tryOnUrl.equals(previousTryOn);
        }
    }

    private MediaSnapshot mediaSnapshot(UUID productId) {
        List<ProductImage> images = imageRepository.findByProductIdOrderBySortOrderAsc(productId);
        List<String> urls = images.stream()
                .map(i -> canonicalImageUrl(i.getImageUrl()))
                .sorted()
                .toList();
        String tryOnUrl = images.stream()
                .filter(i -> ProductImage.TYPE_TRY_ON.equalsIgnoreCase(i.getImageType()))
                .map(i -> canonicalImageUrl(i.getImageUrl()))
                .findFirst()
                .orElse(null);
        String firstUrl = images.isEmpty() ? null : canonicalImageUrl(images.getFirst().getImageUrl());
        return new MediaSnapshot(urls, tryOnUrl, firstUrl);
    }

    /**
     * The brand portal turns legacy R2 links (other than public catalog media) into {@code /uploads/...}
     * before saving them back; both forms point at the same object.
     */
    static String canonicalImageUrl(String url) {
        if (url == null) {
            return "";
        }
        String trimmed = url.trim();
        try {
            URI uri = URI.create(trimmed);
            String host = uri.getHost();
            String path = uri.getPath();
            if (host != null && host.toLowerCase().endsWith(".r2.dev")
                    && (path == null || !path.startsWith("/catalog-media/"))) {
                return StoredMediaPaths.normalizeToUploadPath(trimmed);
            }
        } catch (IllegalArgumentException ignored) {
            // not a URI; compare as typed
        }
        return trimmed;
    }

    private static boolean sameUrl(String a, String b) {
        return Objects.equals(a == null ? null : a.trim(), b == null ? null : b.trim());
    }

    /**
     * Existing variants are matched by id, else by colour + size, so they keep their id;
     * variants dropped from the request are deleted.
     */
    private void syncVariants(UUID productId, List<ProductVariantDto> requested) {
        List<ProductVariant> existing = variantRepository.findByProductId(productId);
        Map<UUID, ProductVariant> byId = new HashMap<>();
        Map<String, ProductVariant> byKey = new HashMap<>();
        for (ProductVariant variant : existing) {
            byId.put(variant.getId(), variant);
            byKey.putIfAbsent(variantKey(variant.getColorName(), variant.getSizeLabel()), variant);
        }

        Set<UUID> kept = new HashSet<>();
        for (ProductVariantDto dto : requested) {
            ProductVariant variant = dto.getId() != null ? byId.get(dto.getId()) : null;
            if (variant == null) {
                variant = byKey.get(variantKey(dto.getColorName(), dto.getSizeLabel()));
            }
            if (variant == null || kept.contains(variant.getId())) {
                kept.add(variantRepository.save(newVariant(productId, dto)).getId());
                continue;
            }
            variant.setColorName(dto.getColorName());
            if (dto.getColorHex() != null) {
                variant.setColorHex(dto.getColorHex());
            }
            variant.setSizeLabel(dto.getSizeLabel());
            if (dto.getSku() != null) {
                variant.setSku(dto.getSku());
            }
            if (dto.getStockStatus() != null) {
                variant.setStockStatus(dto.getStockStatus());
            }
            kept.add(variantRepository.save(variant).getId());
        }

        existing.stream()
                .filter(variant -> !kept.contains(variant.getId()))
                .forEach(variantRepository::delete);
    }

    private static String variantKey(String color, String size) {
        return (color == null ? "" : color.trim().toLowerCase()) + "|" + (size == null ? "" : size.trim().toLowerCase());
    }

    private static ProductVariant newVariant(UUID productId, ProductVariantDto v) {
        return ProductVariant.builder()
                .productId(productId)
                .colorName(v.getColorName())
                .colorHex(v.getColorHex())
                .sizeLabel(v.getSizeLabel())
                .sku(v.getSku())
                .stockStatus(v.getStockStatus() != null ? v.getStockStatus() : com.fitme.common.enums.StockStatus.IN_STOCK)
                .build();
    }

    @Transactional
    public void hideProduct(UUID brandId, UUID productId) {
        Product product = getOwnedProduct(brandId, productId);
        if (product.getStatus() == ProductStatus.INACTIVE) {
            throw new BusinessException("Sản phẩm đã được ẩn");
        }
        product.setStatus(ProductStatus.INACTIVE);
        productRepository.save(product);
    }

    @Transactional
    public void permanentlyDeleteProduct(UUID brandId, UUID productId) {
        Product product = getOwnedProduct(brandId, productId);
        if (product.getStatus() != ProductStatus.INACTIVE) {
            throw new BusinessException("Chỉ có thể xóa vĩnh viễn sản phẩm đã ẩn (Tạm ẩn)");
        }
        if (productRepository.hasCustomerHistory(productId)) {
            throw new ConflictException(
                    "Không thể xóa vĩnh viễn sản phẩm đã có đánh giá, khách quan tâm hoặc lịch sử thử đồ. "
                            + "Hãy giữ ở trạng thái Tạm ẩn.",
                    "PRODUCT_HAS_HISTORY");
        }
        clearRelated(productId);
        productRepository.delete(product);
    }

    @Transactional
    public ProductResponse submitForReview(UUID brandId, UUID productId) {
        Product product = getOwnedProduct(brandId, productId);
        product.setStatus(ProductStatus.PENDING_REVIEW);
        productRepository.save(product);
        return toResponse(product);
    }

    public List<ProductResponse> listPendingProducts() {
        return toResponses(productRepository.findByStatus(ProductStatus.PENDING_REVIEW));
    }

    public List<ProductResponse> listFlaggedProducts() {
        return toResponses(productRepository.findByStatus(ProductStatus.FLAGGED));
    }

    private List<ProductResponse> toResponses(List<Product> products) {
        return toResponses(products, brandPlusService.activePlusBrandIds());
    }

    private List<ProductResponse> toResponses(List<Product> products, Set<UUID> plusBrandIds) {
        Related related = loadRelated(products, brandsOf(products));
        return products.stream()
                .map(p -> toResponse(p, plusBrandIds.contains(p.getBrandId()), related))
                .toList();
    }

    public ProductResponse getAdminProduct(UUID productId) {
        Product product = productRepository.findById(productId)
                .orElseThrow(() -> new NotFoundException("Sản phẩm không tồn tại"));
        return toResponse(product);
    }

    @Transactional
    public ProductResponse approveProduct(UUID productId) {
        Product product = productRepository.findById(productId)
                .orElseThrow(() -> new NotFoundException("Sản phẩm không tồn tại"));
        java.util.List<String> issues = eligibilityService.getModerationIssues(product);
        if (issues.stream().anyMatch(ProductEligibilityService::isBlockingModerationIssue)) {
            throw new BusinessException("Không thể duyệt: " + String.join(", ", issues));
        }
        product.setStatus(ProductStatus.ACTIVE);
        updateAiEligibility(product);
        Product saved = productRepository.save(product);
        replaceReasonTag(productId, "REJECT_REASON", null);
        return toResponse(saved);
    }

    @Transactional
    public ProductResponse rejectProduct(UUID productId, String reason) {
        Product product = productRepository.findById(productId)
                .orElseThrow(() -> new NotFoundException("Sản phẩm không tồn tại"));
        product.setStatus(ProductStatus.REJECTED);
        productRepository.save(product);
        replaceReasonTag(productId, "REJECT_REASON", reason);
        return toResponse(product);
    }

    private static void requireValidPurchaseUrl(String purchaseUrl) {
        if (!UrlValidator.isValidHttpUrl(purchaseUrl)) {
            throw new BusinessException(
                    "Link mua hàng không hợp lệ, cần dạng https://... tới trang sản phẩm của cửa hàng",
                    "INVALID_PURCHASE_URL");
        }
    }

    private static void requireValidImageUrls(List<ProductImageDto> images) {
        if (images == null) {
            return;
        }
        for (ProductImageDto image : images) {
            if (image == null || !UrlValidator.isValidImageUrl(image.getImageUrl())) {
                throw new BusinessException(
                        "Link ảnh sản phẩm không hợp lệ, cần dạng https://... hoặc ảnh tải lên từ FitMe",
                        "INVALID_IMAGE_URL");
            }
        }
    }

    private void replaceReasonTag(UUID productId, String tagType, String reason) {
        tagRepository.findByProductId(productId).stream()
                .filter(t -> tagType.equals(t.getTagType()))
                .forEach(tagRepository::delete);
        if (reason != null && !reason.isBlank()) {
            tagRepository.save(ProductTag.builder()
                    .productId(productId)
                    .tagType(tagType)
                    .tagValue(reason.trim())
                    .build());
        }
    }

    @Transactional
    public ProductResponse flagProduct(UUID productId, String reason) {
        Product product = productRepository.findById(productId)
                .orElseThrow(() -> new NotFoundException("Sản phẩm không tồn tại"));
        product.setStatus(ProductStatus.FLAGGED);
        productRepository.save(product);
        replaceReasonTag(productId, "FLAG_REASON", reason);
        return toResponse(product);
    }

    public Product getEntity(UUID id) {
        return productRepository.findById(id)
                .orElseThrow(() -> new NotFoundException("Sản phẩm không tồn tại"));
    }

    private Product getOwnedProduct(UUID brandId, UUID productId) {
        Product product = productRepository.findById(productId)
                .orElseThrow(() -> new NotFoundException("Sản phẩm không tồn tại"));
        if (!product.getBrandId().equals(brandId)) {
            throw new BusinessException("Sản phẩm không thuộc brand của bạn");
        }
        return product;
    }

    private void clearRelated(UUID productId) {
        imageRepository.findByProductIdOrderBySortOrderAsc(productId).forEach(imageRepository::delete);
        variantRepository.findByProductId(productId).forEach(variantRepository::delete);
        tagRepository.findByProductId(productId).forEach(tagRepository::delete);
        sizeChartRepository.findByProductId(productId).forEach(sizeChartRepository::delete);
    }

    private void saveRelated(UUID productId, CreateProductRequest request) {
        saveImagesTagsAndSizeCharts(productId, request);
        if (request.getVariants() != null) {
            for (ProductVariantDto v : request.getVariants()) {
                variantRepository.save(newVariant(productId, v));
            }
        }
    }

    private void saveImagesTagsAndSizeCharts(UUID productId, CreateProductRequest request) {
        if (request.getImages() != null) {
            int order = 0;
            int tryOnIndex = tryOnImageIndex(request);
            for (int i = 0; i < request.getImages().size(); i++) {
                ProductImageDto img = request.getImages().get(i);
                String type = img.getImageType() != null ? img.getImageType() : ProductImage.TYPE_MAIN;
                if (i == tryOnIndex) {
                    type = ProductImage.TYPE_TRY_ON;
                } else if (ProductImage.TYPE_TRY_ON.equalsIgnoreCase(type)) {
                    type = ProductImage.TYPE_DETAIL;
                }
                imageRepository.save(ProductImage.builder()
                        .productId(productId)
                        .imageUrl(img.getImageUrl())
                        .imageType(type)
                        .sortOrder(img.getSortOrder() != null ? img.getSortOrder() : order++)
                        .build());
            }
        }
        if (request.getTags() != null) {
            for (ProductTagDto t : request.getTags()) {
                if (isSystemTag(t.getTagType())) {
                    continue;
                }
                tagRepository.save(ProductTag.builder()
                        .productId(productId)
                        .tagType(t.getTagType())
                        .tagValue(t.getTagValue())
                        .build());
            }
        }
        if (request.getSizeCharts() != null) {
            for (SizeChartDto sc : request.getSizeCharts()) {
                sizeChartRepository.save(SizeChart.builder()
                        .productId(productId)
                        .sizeLabel(sc.getSizeLabel())
                        .chestCm(sc.getChestCm())
                        .waistCm(sc.getWaistCm())
                        .hipCm(sc.getHipCm())
                        .shoulderCm(sc.getShoulderCm())
                        .lengthCm(sc.getLengthCm())
                        .inseamCm(sc.getInseamCm())
                        .weightMinKg(sc.getWeightMinKg())
                        .weightMaxKg(sc.getWeightMaxKg())
                        .heightMinCm(sc.getHeightMinCm())
                        .heightMaxCm(sc.getHeightMaxCm())
                        .note(sc.getNote())
                        .build());
            }
        }
    }

    /**
     * Index of the single TRY_ON image: the brand's pick, else the first photo. Shoes and accessories
     * are outside VTON scope and get none (-1).
     */
    private static int tryOnImageIndex(CreateProductRequest request) {
        List<ProductImageDto> images = request.getImages();
        if (images.isEmpty() || ProductEligibilityService.isOutsideVtonScope(request.getCategory())) {
            return -1;
        }
        for (int i = 0; i < images.size(); i++) {
            if (ProductImage.TYPE_TRY_ON.equalsIgnoreCase(images.get(i).getImageType())) {
                return i;
            }
        }
        return 0;
    }

    /** META tags are written by the catalog seeder; brands can neither send nor erase them. */
    private static boolean isSystemTag(String tagType) {
        return "META".equals(tagType);
    }

    private void updateAiEligibility(Product product) {
        product.setAiTryOnEligible(eligibilityService.canBeUsedForAiTryOn(product));
        productRepository.save(product);
    }

    private boolean isBrandApproved(UUID brandId) {
        return brandRepository.findById(brandId)
                .map(b -> b.getStatus() == BrandStatus.APPROVED)
                .orElse(false);
    }

    private static boolean isApproved(Brand brand) {
        return brand != null && brand.getStatus() == BrandStatus.APPROVED;
    }

    private Map<UUID, Brand> brandsOf(Collection<Product> products) {
        Set<UUID> ids = products.stream().map(Product::getBrandId).filter(Objects::nonNull).collect(Collectors.toSet());
        return ids.isEmpty() ? Map.of() : brandRepository.findAllById(ids).stream()
                .collect(Collectors.toMap(Brand::getId, b -> b));
    }

    /** Child rows of a product page, loaded with one query per table instead of per product. */
    private record Related(Map<UUID, Brand> brands,
                           Map<UUID, List<ProductImage>> images,
                           Map<UUID, List<ProductVariant>> variants,
                           Map<UUID, List<ProductTag>> tags,
                           Map<UUID, List<SizeChart>> sizeCharts) {
        <T> List<T> of(Map<UUID, List<T>> rows, UUID productId) {
            return rows.getOrDefault(productId, List.of());
        }
    }

    private Related emptyRelated(Map<UUID, Brand> brands) {
        return new Related(brands, Map.of(), Map.of(), Map.of(), Map.of());
    }

    private Related loadRelated(Collection<Product> products, Map<UUID, Brand> brands) {
        List<UUID> ids = products.stream().map(Product::getId).toList();
        if (ids.isEmpty()) {
            return emptyRelated(brands);
        }
        return new Related(brands,
                imageRepository.findByProductIdInOrderBySortOrderAsc(ids).stream()
                        .collect(Collectors.groupingBy(ProductImage::getProductId)),
                variantRepository.findByProductIdIn(ids).stream()
                        .collect(Collectors.groupingBy(ProductVariant::getProductId)),
                tagRepository.findByProductIdIn(ids).stream()
                        .collect(Collectors.groupingBy(ProductTag::getProductId)),
                sizeChartRepository.findByProductIdIn(ids).stream()
                        .collect(Collectors.groupingBy(SizeChart::getProductId)));
    }

    /** Variants + tags only — enough for style/color/size filters without pulling image blobs. */
    private Related loadRelatedForFilter(Collection<Product> products, Map<UUID, Brand> brands) {
        List<UUID> ids = products.stream().map(Product::getId).toList();
        if (ids.isEmpty()) {
            return emptyRelated(brands);
        }
        return new Related(brands,
                Map.of(),
                variantRepository.findByProductIdIn(ids).stream()
                        .collect(Collectors.groupingBy(ProductVariant::getProductId)),
                tagRepository.findByProductIdIn(ids).stream()
                        .collect(Collectors.groupingBy(ProductTag::getProductId)),
                Map.of());
    }

    /** Discover cards need gallery thumbs + gender badge — skip variants/size charts. */
    private Related loadRelatedForPreview(Collection<Product> products, Map<UUID, Brand> brands) {
        List<UUID> ids = products.stream().map(Product::getId).toList();
        if (ids.isEmpty()) {
            return emptyRelated(brands);
        }
        Map<UUID, List<ProductImage>> images = imageRepository.findByProductIdInOrderBySortOrderAsc(ids).stream()
                .collect(Collectors.groupingBy(ProductImage::getProductId));
        Map<UUID, List<ProductTag>> tags = tagRepository.findByProductIdIn(ids).stream()
                .filter(t -> "TARGET_GENDER".equals(t.getTagType()))
                .collect(Collectors.groupingBy(ProductTag::getProductId));
        return new Related(brands, images, Map.of(), tags, Map.of());
    }

    private static boolean needsVariantOrTagFilter(ProductFilter filter) {
        if (filter == null) {
            return false;
        }
        return filter.getStyle() != null
                || filter.getOccasion() != null
                || filter.getColor() != null
                || filter.getSize() != null;
    }

    /** Keep the newest {@code limit} products per brand (by createdAt, then id). */
    static List<Product> limitNewestPerBrand(List<Product> products, int limit) {
        Map<UUID, List<Product>> byBrand = new LinkedHashMap<>();
        for (Product product : products) {
            byBrand.computeIfAbsent(product.getBrandId(), ignored -> new ArrayList<>()).add(product);
        }
        List<Product> limited = new ArrayList<>();
        for (List<Product> group : byBrand.values()) {
            group.sort(Comparator
                    .comparing(Product::getCreatedAt, Comparator.nullsLast(Comparator.reverseOrder()))
                    .thenComparing(Product::getId, Comparator.reverseOrder()));
            limited.addAll(group.subList(0, Math.min(limit, group.size())));
        }
        return limited;
    }

    private boolean matchesFilter(Product p, ProductFilter filter, Related related) {
        if (filter == null) return true;
        if (filter.getBrandId() != null && !filter.getBrandId().equals(p.getBrandId())) return false;
        if (filter.getCategory() != null && !ProductCategoryGroups.matchesGroup(p.getCategory(), filter.getCategory())) {
            return false;
        }
        if (filter.getPriceMin() != null && p.getPrice() != null && p.getPrice().compareTo(filter.getPriceMin()) < 0) return false;
        if (filter.getPriceMax() != null && p.getPrice() != null && p.getPrice().compareTo(filter.getPriceMax()) > 0) return false;
        if (filter.getFitType() != null && p.getFitType() != filter.getFitType()) return false;
        if (filter.isAiTryOnEligible() && !p.isAiTryOnEligible()) return false;
        if (filter.getStyle() != null || filter.getOccasion() != null || filter.getColor() != null || filter.getSize() != null) {
            List<ProductTag> tags = related.of(related.tags(), p.getId());
            List<ProductVariant> variants = related.of(related.variants(), p.getId());
            if (filter.getStyle() != null && tags.stream().noneMatch(t -> "STYLE".equals(t.getTagType()) && t.getTagValue().equalsIgnoreCase(filter.getStyle()))) return false;
            if (filter.getOccasion() != null && tags.stream().noneMatch(t -> "OCCASION".equals(t.getTagType()) && t.getTagValue().equalsIgnoreCase(filter.getOccasion()))) return false;
            if (filter.getColor() != null && variants.stream().noneMatch(v -> filter.getColor().equalsIgnoreCase(v.getColorName()))) return false;
            if (filter.getSize() != null && variants.stream().noneMatch(v -> filter.getSize().equalsIgnoreCase(v.getSizeLabel()))) return false;
        }
        if (filter.getSearch() != null && !filter.getSearch().isBlank()) {
            String q = filter.getSearch().trim().toLowerCase();
            Brand brand = related.brands().get(p.getBrandId());
            String brandName = brand != null && brand.getName() != null ? brand.getName() : "";
            boolean brandMatch = brandName.toLowerCase().contains(q);
            boolean productMatch =
                    (p.getName() != null && p.getName().toLowerCase().contains(q))
                            || (p.getDescription() != null && p.getDescription().toLowerCase().contains(q))
                            || (p.getCategory() != null && p.getCategory().toLowerCase().contains(q));
            if (!brandMatch && !productMatch) return false;
        }
        return true;
    }

    public ProductResponse toResponse(Product product) {
        return toResponse(product, brandPlusService.isPlusActive(product.getBrandId()));
    }

    private ProductResponse toResponse(Product product, boolean plusBrand) {
        return toResponse(product, plusBrand, loadRelated(List.of(product), brandsOf(List.of(product))), null, false);
    }

    private ProductResponse toResponse(Product product, boolean plusBrand, Related related) {
        return toResponse(product, plusBrand, related, null, false);
    }

    private ProductResponse toResponse(
            Product product,
            boolean plusBrand,
            Related related,
            Integer brandProductTotal,
            boolean preview) {
        UUID productId = product.getId();
        Brand brand = related.brands().get(product.getBrandId());
        String brandName = brand != null ? brand.getName() : null;
        List<ProductImage> images = related.of(related.images(), productId);
        // Card hover uses at most 2 frames; drop the rest from Discover payloads.
        List<ProductImage> responseImages = preview && images.size() > 2 ? images.subList(0, 2) : images;
        return ProductResponse.builder()
                .id(productId)
                .brandId(product.getBrandId())
                .brandName(brandName)
                .plusBrand(plusBrand)
                .name(product.getName())
                .description(preview ? null : product.getDescription())
                .category(product.getCategory())
                .price(product.getPrice())
                .currency(product.getCurrency())
                .material(preview ? null : product.getMaterial())
                .fitType(product.getFitType())
                .purchaseUrl(preview ? null : product.getPurchaseUrl())
                .purchaseChannel(preview ? null : product.getPurchaseChannel())
                .stockStatus(product.getStockStatus())
                .status(product.getStatus())
                .sponsored(product.isSponsored())
                .aiTryOnEligible(product.isAiTryOnEligible())
                .canShowBuyButton(eligibilityService.canShowBuyButton(product, !images.isEmpty()))
                .images(responseImages.stream()
                        .map(i -> ProductImageDto.builder().imageUrl(i.getImageUrl()).imageType(i.getImageType()).sortOrder(i.getSortOrder()).build())
                        .toList())
                .variants(preview ? List.of() : related.of(related.variants(), productId).stream()
                        .map(v -> ProductVariantDto.builder().id(v.getId()).colorName(v.getColorName()).colorHex(v.getColorHex())
                                .sizeLabel(v.getSizeLabel()).sku(v.getSku()).stockStatus(v.getStockStatus())
                                .build())
                        .toList())
                .tags(related.of(related.tags(), productId).stream()
                        .filter(t -> !preview || "TARGET_GENDER".equals(t.getTagType()))
                        .map(t -> ProductTagDto.builder().tagType(t.getTagType()).tagValue(t.getTagValue()).build())
                        .toList())
                .sizeCharts(preview ? List.of() : related.of(related.sizeCharts(), productId).stream()
                        .map(sc -> SizeChartDto.builder()
                                .sizeLabel(sc.getSizeLabel())
                                .chestCm(sc.getChestCm())
                                .waistCm(sc.getWaistCm())
                                .hipCm(sc.getHipCm())
                                .shoulderCm(sc.getShoulderCm())
                                .lengthCm(sc.getLengthCm())
                                .inseamCm(sc.getInseamCm())
                                .weightMinKg(sc.getWeightMinKg())
                                .weightMaxKg(sc.getWeightMaxKg())
                                .heightMinCm(sc.getHeightMinCm())
                                .heightMaxCm(sc.getHeightMaxCm())
                                .note(sc.getNote())
                                .build())
                        .toList())
                .createdAt(product.getCreatedAt())
                .brandProductTotal(brandProductTotal)
                .build();
    }

    @lombok.Data
    public static class ProductFilter {
        private UUID brandId;
        private String category;
        private BigDecimal priceMin;
        private BigDecimal priceMax;
        private String style;
        private String occasion;
        private String color;
        private com.fitme.common.enums.FitPreference fitType;
        private String size;
        private String search;
        private boolean aiTryOnEligible;
        /**
         * When set (e.g. Discover preview), return at most this many newest products per brand
         * and populate {@link ProductResponse#getBrandProductTotal()}.
         */
        private Integer limitPerBrand;
    }
}
