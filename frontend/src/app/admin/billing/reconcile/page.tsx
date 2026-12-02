"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Scale } from "lucide-react";
import { adminBillingApi } from "@/services/billing-api";
import { PortalAdminPage } from "@/components/portal/PortalAdminPage";
import {
  PortalDataTable,
  PortalDataTableBody,
  PortalDataTableHead,
  portalTableTdClass,
  portalTableThClass,
} from "@/components/portal/PortalDataTable";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatApiDate } from "@/lib/date-format";
import { portalCardClass } from "@/lib/design-tokens";
import { getUserErrorMessage } from "@/lib/user-error-message";
import { toast } from "@/stores/toast-store";
import { formatPrice } from "@/utils/format-price";
import type { BillingReconcileMatchKind, BillingReconcileRow } from "@/types/billing";

const DAY_OPTIONS = [7, 14, 30] as const;

const MATCH_LABELS: Record<BillingReconcileMatchKind, string> = {
  MATCH: "Khớp",
  DB_PAID_PAYOS_UNPAID: "DB đã PAID, PayOS chưa",
  PAYOS_PAID_DB_NOT_ACTIVATED: "PayOS PAID, DB chưa kích hoạt",
  AMOUNT_MISMATCH: "Lệch số tiền",
  PAYOS_UNAVAILABLE: "Không lấy được PayOS",
};

const ORDER_TYPE_LABELS = { CONSUMER: "Premium", BRAND: "Brand Plus" } as const;

function matchVariant(kind: BillingReconcileMatchKind): "success" | "warning" | "outline" | "secondary" {
  if (kind === "MATCH") return "success";
  if (kind === "PAYOS_UNAVAILABLE") return "secondary";
  if (kind === "AMOUNT_MISMATCH" || kind === "PAYOS_PAID_DB_NOT_ACTIVATED") return "outline";
  return "warning";
}

export default function AdminBillingReconcilePage() {
  const [days, setDays] = useState<number>(7);
  const queryClient = useQueryClient();
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["admin-billing-reconcile", days],
    queryFn: () => adminBillingApi.getReconcile(days),
  });

  const activateMutation = useMutation({
    mutationFn: ({ orderType, orderId }: { orderType: string; orderId: string }) =>
      adminBillingApi.activateCommerceOrder(orderType, orderId),
    onSuccess: () => {
      toast.success("Đã kích hoạt gói theo PayOS");
      void queryClient.invalidateQueries({ queryKey: ["admin-billing-reconcile"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-commerce-overview"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-commerce-orders"] });
    },
    onError: (err) => toast.error(getUserErrorMessage(err, "Không kích hoạt được đơn")),
  });

  const mismatches = data?.filter((r) => r.matchKind !== "MATCH") ?? [];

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
          {DAY_OPTIONS.map((d) => (
            <Button key={d} size="sm" variant={days === d ? "default" : "outline"} onClick={() => setDays(d)}>
              {d} ngày
            </Button>
          ))}
        </div>
      }
    >
      {data && (
        <div className="space-y-4">
          {mismatches.length > 0 && <MismatchWarning count={mismatches.length} />}
          <ReconcileTable
            rows={data}
            activatingId={activateMutation.isPending ? activateMutation.variables?.orderId : null}
            onActivate={(row) =>
              activateMutation.mutate({ orderType: row.orderType, orderId: row.orderId })
            }
          />
        </div>
      )}
    </PortalAdminPage>
  );
}

function MismatchWarning({ count }: { count: number }) {
  return (
    <div className={portalCardClass + " flex items-start gap-3 border-amber-200 bg-amber-50/80 p-4 text-sm text-amber-950"}>
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
      <p>
        Có <strong>{count}</strong> dòng không khớp — ưu tiên xử lý{" "}
        <strong>PayOS PAID, DB chưa kích hoạt</strong> bằng nút Kích hoạt.
      </p>
    </div>
  );
}

function ReconcileTable({
  rows,
  activatingId,
  onActivate,
}: {
  rows: BillingReconcileRow[];
  activatingId?: string | null;
  onActivate: (row: BillingReconcileRow) => void;
}) {
  return (
    <div className={portalCardClass + " overflow-hidden p-0"}>
      <div className="flex items-center gap-2 border-b border-border/60 px-4 py-3 text-sm text-muted-foreground">
        <Scale className="h-4 w-4" aria-hidden />
        {rows.length} đơn (PENDING + PAID)
      </div>
      <PortalDataTable>
        <PortalDataTableHead>
          <tr>
            <th className={portalTableThClass}>Loại</th>
            <th className={portalTableThClass}>Khách / Brand</th>
            <th className={portalTableThClass}>Mã PayOS</th>
            <th className={portalTableThClass}>Số tiền</th>
            <th className={portalTableThClass}>DB</th>
            <th className={portalTableThClass}>PayOS</th>
            <th className={portalTableThClass}>Thời gian</th>
            <th className={portalTableThClass}>Kết quả</th>
            <th className={portalTableThClass} />
          </tr>
        </PortalDataTableHead>
        <PortalDataTableBody>
          {rows.map((row) => (
            <tr key={`${row.orderType}-${row.orderId}`}>
              <td className={portalTableTdClass}>{ORDER_TYPE_LABELS[row.orderType]}</td>
              <td className={portalTableTdClass}>
                <p className="font-medium">{row.partyName || "—"}</p>
                <p className="text-xs text-muted-foreground">{row.partyEmail || "—"}</p>
              </td>
              <td className={portalTableTdClass + " font-mono text-xs"}>{row.payosOrderCode}</td>
              <td className={portalTableTdClass + " tabular-nums"}>
                {formatPrice(row.amountVnd ?? 0)}
                {row.payosAmountVnd != null && row.payosAmountVnd !== row.amountVnd ? (
                  <p className="text-xs text-amber-700">PayOS: {formatPrice(row.payosAmountVnd)}</p>
                ) : null}
              </td>
              <td className={portalTableTdClass}>{row.dbStatus}</td>
              <td className={portalTableTdClass}>{row.payosStatus ?? "—"}</td>
              <td className={portalTableTdClass + " text-xs text-muted-foreground"}>
                <div>{formatApiDate(row.createdAt)}</div>
                {row.paidAt ? <div>TT: {formatApiDate(row.paidAt)}</div> : null}
              </td>
              <td className={portalTableTdClass}>
                <Badge variant={matchVariant(row.matchKind)}>{MATCH_LABELS[row.matchKind]}</Badge>
              </td>
              <td className={portalTableTdClass}>
                {row.matchKind === "PAYOS_PAID_DB_NOT_ACTIVATED" ? (
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={activatingId === row.orderId}
                    onClick={() => onActivate(row)}
                  >
                    {activatingId === row.orderId ? "…" : "Kích hoạt"}
                  </Button>
                ) : null}
              </td>
            </tr>
          ))}
        </PortalDataTableBody>
      </PortalDataTable>
    </div>
  );
}
