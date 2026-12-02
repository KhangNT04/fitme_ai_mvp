"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle } from "lucide-react";
import { BillingReconcileTable } from "@/components/admin/BillingReconcileTable";
import { adminBillingApi } from "@/services/billing-api";
import { PortalAdminPage } from "@/components/portal/PortalAdminPage";
import { Button } from "@/components/ui/button";
import { portalCardClass } from "@/lib/design-tokens";
import { getUserErrorMessage } from "@/lib/user-error-message";
import { toast } from "@/stores/toast-store";
import type { BillingReconcileOrderType, BillingReconcileRow } from "@/types/billing";

const DAY_OPTIONS = [7, 14, 30] as const;

export default function AdminBillingReconcilePage() {
  const [days, setDays] = useState<number>(7);
  const queryClient = useQueryClient();
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["admin-billing-reconcile", days],
    queryFn: () => adminBillingApi.getReconcile(days),
  });

  const activateMutation = useMutation({
    mutationFn: ({ audience, orderId }: { audience: BillingReconcileOrderType; orderId: string }) =>
      adminBillingApi.activateCommerceOrder(audience, orderId),
    onSuccess: () => {
      toast.success("Đã kích hoạt gói theo PayOS");
      void queryClient.invalidateQueries({ queryKey: ["admin-billing-reconcile"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-commerce-overview"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-commerce-orders"] });
    },
    onError: (err) => toast.error(getUserErrorMessage(err, "Không kích hoạt được đơn")),
  });

  const mismatches = data?.filter((r) => r.matchKind !== "MATCH") ?? [];

  function onActivate(row: BillingReconcileRow) {
    activateMutation.mutate({ audience: row.orderType, orderId: row.orderId });
  }

  return (
    <PortalAdminPage
      title="Đối soát PayOS"
      description="So sánh đơn Premium và Brand Plus với PayOS — số tiền, khách/brand, và kích hoạt tay khi webhook bị miss."
      isLoading={isLoading}
      error={error}
      onRetry={() => refetch()}
      empty={data != null && data.length === 0}
      emptyTitle="Không có đơn trong khoảng thời gian này"
      emptyDescription="Thử tăng số ngày hoặc chờ đơn thanh toán mới."
      skeleton="list"
      headerActions={
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="outline" asChild>
            <Link href="/admin/billing/commerce">Doanh thu & đối soát</Link>
          </Button>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Khoảng thời gian">
            {DAY_OPTIONS.map((d) => (
              <Button key={d} size="sm" variant={days === d ? "default" : "outline"} onClick={() => setDays(d)}>
                {d} ngày
              </Button>
            ))}
          </div>
        </div>
      }
    >
      {data && (
        <div className="space-y-4">
          {mismatches.length > 0 && (
            <div className={portalCardClass + " flex items-start gap-3 border-amber-200 bg-amber-50/80 p-4 text-sm text-amber-950"}>
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              <p>
                Có <strong>{mismatches.length}</strong> dòng không khớp — ưu tiên xử lý{" "}
                <strong>PayOS PAID, DB chưa kích hoạt</strong> bằng nút Kích hoạt.
              </p>
            </div>
          )}
          <BillingReconcileTable
            rows={data}
            activatingId={activateMutation.isPending ? activateMutation.variables?.orderId : null}
            onActivate={onActivate}
          />
        </div>
      )}
    </PortalAdminPage>
  );
}
