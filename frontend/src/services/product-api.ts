import apiClient, { unwrap } from "./api-client";
import { mapProduct, type BackendProduct } from "./product-mapper";
import type { Product, ProductFilters, ProductListResponse } from "@/types/product";

type BackendProductPage = {
  items?: BackendProduct[];
  page?: number;
  size?: number;
  pageSize?: number;
  total?: number;
};

function mapListResponse(data: BackendProduct[] | BackendProductPage | ProductListResponse): ProductListResponse {
  if (Array.isArray(data)) {
    const items = data.map(mapProduct);
    return { items, total: items.length, page: 0, pageSize: items.length };
  }
  const pageSize = data.pageSize ?? ("size" in data ? data.size : undefined) ?? (data.items?.length ?? 0);
  return {
    items: (data.items || []).map((item) => mapProduct(item as unknown as BackendProduct)),
    total: data.total ?? data.items?.length ?? 0,
    page: data.page ?? 0,
    pageSize,
  };
}

export const productApi = {
  list: async (filters?: ProductFilters): Promise<ProductListResponse> => {
    const res = await apiClient.get("/products", {
      params: {
        ...filters,
        // BE uses pageSize for brand pagination; keep garment size on `size` / sizeLabel only.
        page: filters?.page,
        pageSize: filters?.pageSize,
      },
    });
    return mapListResponse(unwrap(res) as BackendProduct[] | BackendProductPage | ProductListResponse);
  },
  getById: async (id: string): Promise<Product> => {
    const res = await apiClient.get(`/products/${id}`);
    return mapProduct(unwrap(res) as BackendProduct);
  },
  getSimilar: async (id: string): Promise<Product[]> => {
    const res = await apiClient.get(`/products/${id}/similar`);
    const data = unwrap(res) as BackendProduct[];
    return (Array.isArray(data) ? data : []).map(mapProduct);
  },
  /** Best-effort view tracking for brand analytics; never surfaces errors. */
  recordView: async (id: string): Promise<void> => {
    try {
      await apiClient.post(`/products/${id}/view`);
    } catch {
      // Analytics must not affect browsing.
    }
  },
};

export { mapProduct, toBackendProductRequest } from "./product-mapper";
