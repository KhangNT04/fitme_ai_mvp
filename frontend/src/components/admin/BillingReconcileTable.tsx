"use client";

import { Scale } from "lucide-react";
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
import { formatPrice } from "@/utils/format-price";
import type { BillingReconcileMatchKind, BillingReconcileRow } from "@/types/billing";

export const BILLING_RECONCILE_MATCH_LABELS: Record<BillingReconcileMatchKind, string> = {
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

export function BillingReconcileTable({
  rows,
  activatingId,
  onActivate,
  showHeaderCount = true,
}: {
  rows: BillingReconcileRow[];
  activatingId?: string | null;
  onActivate: (row: BillingReconcileRow) => void;
  showHeaderCount?: boolean;
}) {
  if (rows.length === 0) {
    return <p className="text-sm text-muted-foreground">Không có đơn PENDING/PAID trong kỳ.</p>;
  }

  return (
    <div className={portalCardClass + " overflow-hidden p-0"}>
      {showHeaderCount ? (
        <div className="flex items-center gap-2 border-b border-border/60 px-4 py-3 text-sm text-muted-foreground">
          <Scale className="h-4 w-4" aria-hidden />
          {rows.length} đơn (PENDING + PAID)
        </div>
      ) : null}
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
            <th className={portalTableThClass}>
              <span className="sr-only">Thao tác</span>
            </th>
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
                <Badge variant={matchVariant(row.matchKind)}>
                  {BILLING_RECONCILE_MATCH_LABELS[row.matchKind]}
                </Badge>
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
