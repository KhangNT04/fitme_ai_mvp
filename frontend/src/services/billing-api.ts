import apiClient, { unwrap } from "./api-client";
import type {
  AdminBrandSubscription,
  BillingPlan,
  BillingPlanWrite,
  BillingReconcileRow,
  CommerceOrderRow,
  CommerceOverview,
  CommerceSubscriptionRow,
  PlanAudience,
} from "@/types/billing";

export const adminBillingApi = {
  getPlans: async (audience?: PlanAudience): Promise<BillingPlan[]> => {
    const res = await apiClient.get("/admin/billing/plans", {
      params: audience ? { audience } : undefined,
    });
    return unwrap(res);
  },
  getPlan: async (id: string): Promise<BillingPlan> => {
    try {
      const res = await apiClient.get(`/admin/billing/plans/${id}`);
      return unwrap(res);
    } catch {
      const plans = await adminBillingApi.getPlans();
      const plan = plans.find((item) => item.id === id);
      if (!plan) throw new Error("Gói không tồn tại");
      return plan;
    }
  },
  createPlan: async (data: BillingPlanWrite): Promise<BillingPlan> => {
    const res = await apiClient.post("/admin/billing/plans", data);
    return unwrap(res);
  },
  updatePlan: async (id: string, data: BillingPlanWrite): Promise<BillingPlan> => {
    const res = await apiClient.put(`/admin/billing/plans/${id}`, data);
    return unwrap(res);
  },
  deletePlan: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/billing/plans/${id}`);
  },
  getBrandSubscriptions: async (): Promise<AdminBrandSubscription[]> => {
    const res = await apiClient.get("/admin/brand-subscriptions");
    const data = unwrap<AdminBrandSubscription[]>(res);
    return Array.isArray(data) ? data : [];
  },
  /** Global switch: show or hide every paid consumer plan for users. */
  getPaidVisibility: async (): Promise<boolean> => {
    const res = await apiClient.get("/admin/pricing/visibility");
    return Boolean((unwrap(res) as { showPaid: boolean }).showPaid);
  },
  setPaidVisibility: async (showPaid: boolean): Promise<boolean> => {
    const res = await apiClient.put("/admin/pricing/visibility", { showPaid });
    return Boolean((unwrap(res) as { showPaid: boolean }).showPaid);
  },
  getReconcile: async (days = 7): Promise<BillingReconcileRow[]> => {
    const res = await apiClient.get("/admin/billing/reconcile", { params: { days } });
    const data = unwrap<BillingReconcileRow[]>(res);
    return Array.isArray(data) ? data : [];
  },
  getCommerceOverview: async (days = 30): Promise<CommerceOverview> => {
    const res = await apiClient.get("/admin/billing/commerce/overview", { params: { days } });
    return unwrap(res);
  },
  getCommerceOrders: async (params: {
    days?: number;
    audience?: string;
    status?: string;
    q?: string;
  } = {}): Promise<CommerceOrderRow[]> => {
    const res = await apiClient.get("/admin/billing/commerce/orders", { params });
    const data = unwrap<CommerceOrderRow[]>(res);
    return Array.isArray(data) ? data : [];
  },
  downloadCommerceOrdersCsv: async (params: {
    days?: number;
    audience?: string;
    status?: string;
    q?: string;
  } = {}): Promise<{ blob: Blob; filename: string }> => {
    const res = await apiClient.get("/admin/billing/commerce/orders/export", {
      params,
      responseType: "blob",
    });
    const disposition = String(res.headers["content-disposition"] ?? "");
    const match = /filename="?([^";]+)"?/i.exec(disposition);
    return { blob: res.data as Blob, filename: match?.[1] ?? "fitme-commerce-orders.csv" };
  },
  getCommerceSubscriptions: async (audience?: string): Promise<CommerceSubscriptionRow[]> => {
    const res = await apiClient.get("/admin/billing/commerce/subscriptions", {
      params: audience ? { audience } : undefined,
    });
    const data = unwrap<CommerceSubscriptionRow[]>(res);
    return Array.isArray(data) ? data : [];
  },
  activateCommerceOrder: async (
    audience: "CONSUMER" | "BRAND",
    orderId: string,
  ): Promise<CommerceOrderRow> => {
    const res = await apiClient.post(`/admin/billing/commerce/orders/${audience}/${orderId}/activate`);
    return unwrap(res);
  },
};
