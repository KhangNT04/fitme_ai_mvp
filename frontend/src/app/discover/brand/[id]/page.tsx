"use client";

import Image from "next/image";
import { useMemo, useState } from "react";
import { useParams } from "next/navigation";
import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { productApi } from "@/services/product-api";
import { publicBrandApi } from "@/services/brand-api";
import { useDebouncedValue } from "@/hooks/use-debounced-value";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { BrandPlusBadge } from "@/components/common/BrandPlusBadge";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ProductCard } from "@/components/common/ProductCard";
import { LoadingSkeleton } from "@/components/common/LoadingSkeleton";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { PageShell } from "@/components/layout/PageShell";
import { CollapsingPageHeader } from "@/components/layout/CollapsingPageHeader";
import { PRODUCT_CATEGORIES } from "@/utils/constants";
import { catalogProductGridClass, consumerPageShellClass } from "@/lib/design-tokens";
import { categoryFilterLabel } from "@/lib/product-category";

const ALL_CATEGORIES = "all";
const PAGE_SIZE = 24;

function nextProductPage(last: { page: number; pageSize: number; total: number; items: unknown[] }): number | undefined {
  const loaded = (last.page + 1) * last.pageSize;
  return last.items.length > 0 && loaded < last.total ? last.page + 1 : undefined;
}

export default function DiscoverBrandPage() {
  const params = useParams<{ id: string }>();
  const brandId = params.id;

  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search, 300);
  const [category, setCategory] = useState(ALL_CATEGORIES);
  const [aiOnly, setAiOnly] = useState(false);

  const {
    data: brand,
    isLoading: brandLoading,
    error: brandError,
    refetch: refetchBrand,
  } = useQuery({
    queryKey: ["brands", "public", brandId],
    queryFn: () => publicBrandApi.getById(brandId),
    enabled: !!brandId,
  });

  const {
    data: productsPages,
    isLoading: productsLoading,
    isFetching: productsFetching,
    isFetchingNextPage,
    hasNextPage,
    fetchNextPage,
    error: productsError,
    refetch: refetchProducts,
  } = useInfiniteQuery({
    queryKey: ["products", "brand", brandId, debouncedSearch, category, aiOnly],
    queryFn: ({ pageParam }) =>
      productApi.list({
        brandId,
        search: debouncedSearch || undefined,
        category: category === ALL_CATEGORIES ? undefined : category,
        aiTryOnEligible: aiOnly || undefined,
        page: pageParam,
        pageSize: PAGE_SIZE,
      }),
    initialPageParam: 0,
    getNextPageParam: nextProductPage,
    enabled: !!brandId,
    staleTime: 60_000,
  });

  const items = useMemo(
    () => productsPages?.pages.flatMap((page) => page.items) ?? [],
    [productsPages],
  );
  const total = productsPages?.pages[productsPages.pages.length - 1]?.total ?? items.length;

  const isLoading = brandLoading || productsLoading;
  const error = brandError || productsError;
  const refetch = () => {
    void refetchBrand();
    void refetchProducts();
  };

  const hasActiveFilters = category !== ALL_CATEGORIES || aiOnly || search.trim().length > 0;
  const brandName = brand?.name ?? "Thương hiệu";
  const hasData = !!productsPages;

  const clearFilters = () => {
    setSearch("");
    setCategory(ALL_CATEGORIES);
    setAiOnly(false);
  };

  return (
    <PageShell width="full" className={consumerPageShellClass}>
      <CollapsingPageHeader
        title={brandName}
        subtitle={hasData ? `${total} sản phẩm` : "Đang tải..."}
        backHref="/discover"
        backLabel="Khám phá"
        trailing={
          <>
            <Input
              data-discover-search
              placeholder="Tìm trong thương hiệu..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="h-8 min-w-0 flex-1 rounded-full border-border/60 bg-white px-2.5 text-xs sm:h-9 sm:w-40 sm:flex-none sm:px-3 sm:text-sm"
            />
            <Select value={category} onValueChange={setCategory}>
              <SelectTrigger className="h-8 min-w-[6.5rem] rounded-full border-border/60 bg-white px-2.5 text-xs sm:h-9 sm:min-w-[7.5rem] sm:text-sm">
                <SelectValue placeholder="Danh mục">
                  {categoryFilterLabel(category, ALL_CATEGORIES)}
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value={ALL_CATEGORIES}>Tất cả</SelectItem>
                {PRODUCT_CATEGORIES.map((c) => (
                  <SelectItem key={c} value={c}>
                    {c}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button
              size="sm"
              variant={aiOnly ? "default" : "outline"}
              className="h-8 shrink-0 rounded-full px-2.5 text-[10px] sm:h-9 sm:px-3 sm:text-xs"
              onClick={() => setAiOnly(!aiOnly)}
            >
              Thử AI
            </Button>
          </>
        }
      />

      {brand && (
        <div className="mb-4 flex items-center gap-3 border-b border-border/40 pb-3 sm:mb-5 sm:gap-4 sm:pb-4">
          {brand.logoUrl ? (
            <div className="relative h-12 w-12 shrink-0 overflow-hidden rounded-full border border-border/50 bg-white sm:h-14 sm:w-14">
              <Image src={brand.logoUrl} alt="" fill className="object-cover" sizes="56px" unoptimized />
            </div>
          ) : (
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-primary/10 text-lg font-bold text-primary sm:h-14 sm:w-14">
              {brandName.charAt(0).toUpperCase()}
            </div>
          )}
          <div className="min-w-0">
            <div className="flex min-w-0 items-center gap-2">
              <h2 className="truncate font-display text-lg font-bold text-foreground sm:text-xl">{brandName}</h2>
              {brand.plusBrand && <BrandPlusBadge />}
            </div>
            {brand.description && (
              <p className="mt-0.5 line-clamp-2 text-sm text-muted-foreground">{brand.description}</p>
            )}
          </div>
        </div>
      )}

      {hasActiveFilters && (
        <div className="mb-4 flex flex-wrap items-center gap-2 text-sm">
          <span className="text-muted-foreground">Đang lọc:</span>
          {category !== ALL_CATEGORIES && (
            <Badge variant="secondary">{categoryFilterLabel(category, ALL_CATEGORIES)}</Badge>
          )}
          {aiOnly && <Badge variant="secondary">Thử AI</Badge>}
          {search.trim() && <Badge variant="secondary">&quot;{search.trim()}&quot;</Badge>}
          <Button type="button" variant="ghost" className="h-auto px-0 text-xs" onClick={clearFilters}>
            Xóa tất cả
          </Button>
        </div>
      )}

      <div>
        {isLoading && !hasData && <LoadingSkeleton />}
        {error && !hasData && <ErrorState onRetry={() => refetch()} />}
        {hasData && items.length === 0 && (
          <EmptyState
            title="Không tìm thấy sản phẩm"
            description="Thương hiệu này chưa có sản phẩm phù hợp bộ lọc hiện tại."
          />
        )}
        {items.length > 0 && (
          <>
            <div
              className={
                productsFetching && !productsLoading && !isFetchingNextPage
                  ? `${catalogProductGridClass} opacity-70 transition-opacity duration-200`
                  : catalogProductGridClass
              }
            >
              {items.map((p, index) => (
                <ProductCard
                  key={p.id}
                  product={p}
                  size="catalog"
                  imagePriority={index < 8}
                  imageEager={index < 8}
                />
              ))}
            </div>
            {hasNextPage && (
              <div className="mt-6 flex justify-center">
                <Button
                  type="button"
                  variant="outline"
                  className="rounded-full"
                  disabled={isFetchingNextPage}
                  onClick={() => void fetchNextPage()}
                >
                  {isFetchingNextPage ? "Đang tải..." : "Tải thêm"}
                </Button>
              </div>
            )}
          </>
        )}
      </div>
    </PageShell>
  );
}
