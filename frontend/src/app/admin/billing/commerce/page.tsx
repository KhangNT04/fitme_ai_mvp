"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Building2,
  Download,
  Receipt,
  Scale,
  Search,
  UserRound,
  Wallet,
} from "lucide-react";
import { BillingReconcileTable } from "@/components/admin/BillingReconcileTable";
import { StatCard, StatCardGrid } from "@/components/common/AnalyticsChart";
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
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { formatApiDate } from "@/lib/date-format";
import { portalCardClass } from "@/lib/design-tokens";
import { getUserErrorMessage } from "@/lib/user-error-message";
import { adminBillingApi } from "@/services/billing-api";
import { toast } from "@/stores/toast-store";
import { formatPrice } from "@/utils/format-price";
import type {
  BillingOrderStatus,
  BillingReconcileOrderType,
  BillingReconcileRow,
  CommerceAudience,
  CommerceOrderRow,
  CommerceSubscriptionRow,
} from "@/types/billing";

const DAY_OPTIONS = [7, 14, 30, 90] as const;

const STATUS_LABELS: Record<BillingOrderStatus, string> = {
  PENDING: "Chờ thanh toán",
  PAID: "Đã thanh toán",
  FAILED: "Thất bại",
  CANCELLED: "Đã hủy",
  EXPIRED: "Hết hạn",
};

function audienceLabel(audience: string) {
  return audience === "BRAND" ? "Brand Plus" : "Premium";
}

function statusVariant(status: string): "success" | "warning" | "outline" | "secondary" {
  if (status === "PAID" || status === "ACTIVE") return "success";
  if (status === "PENDING") return "warning";
  if (status === "FAILED" || status === "EXPIRED") return "outline";
  return "secondary";
}

export default function AdminBillingCommercePage() {
  const [days, setDays] = useState<number>(30);
  const [audience, setAudience] = useState<string>("ALL");
  const [status, setStatus] = useState<string>("ALL");
  const [q, setQ] = useState("");
  const [search, setSearch] = useState("");
  const [tab, setTab] = useState("orders");
  const queryClient = useQueryClient();

  const overviewQuery = useQuery({
    queryKey: ["admin-commerce-overview", days],
    queryFn: () => adminBillingApi.getCommerceOverview(days),
  });

  const ordersQuery = useQuery({
    queryKey: ["admin-commerce-orders", days, audience, status, search],
    queryFn: () =>
      adminBillingApi.getCommerceOrders({
        days,
        audience: audience === "ALL" ? undefined : audience,
        status: status === "ALL" ? undefined : status,
        q: search || undefined,
      }),
  });

  const subscriptionsQuery = useQuery({
    queryKey: ["admin-commerce-subscriptions", audience],
    queryFn: () =>
      adminBillingApi.getCommerceSubscriptions(audience === "ALL" ? undefined : audience),
    enabled: tab === "subscriptions",
  });

  const reconcileQuery = useQuery({
    queryKey: ["admin-billing-reconcile", days],
    queryFn: () => adminBillingApi.getReconcile(days),
    enabled: tab === "reconcile",
  });

  const activateMutation = useMutation({
    mutationFn: ({ audience, orderId }: { audience: CommerceAudience; orderId: string }) =>
      adminBillingApi.activateCommerceOrder(audience, orderId),
    onSuccess: () => {
      toast.success("Đã kích hoạt gói theo PayOS");
      void queryClient.invalidateQueries({ queryKey: ["admin-commerce-overview"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-commerce-orders"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-commerce-subscriptions"] });
      void queryClient.invalidateQueries({ queryKey: ["admin-billing-reconcile"] });
    },
    onError: (err) => toast.error(getUserErrorMessage(err, "Không kích hoạt được đơn")),
  });

  const loading = overviewQuery.isLoading || ordersQuery.isLoading;
  const error = overviewQuery.error || ordersQuery.error;

  async function handleExport() {
    try {
      const { blob, filename } = await adminBillingApi.downloadCommerceOrdersCsv({
        days,
        audience: audience === "ALL" ? undefined : audience,
        status: status === "ALL" ? undefined : status,
        q: search || undefined,
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(getUserErrorMessage(err, "Không tải được CSV"));
    }
  }

  function activateFromReconcile(row: BillingReconcileRow) {
    activateMutation.mutate({
      audience: row.orderType as BillingReconcileOrderType,
      orderId: row.orderId,
    });
  }

  return (
    <PortalAdminPage
      title="Doanh thu & đối soát"
      description="Theo dõi doanh thu Premium và Brand Plus, sổ giao dịch, thuê bao đang hiệu lực và lệch PayOS."
      isLoading={loading}
      error={error}
      onRetry={() => {
        void overviewQuery.refetch();
        void ordersQuery.refetch();
      }}
      skeleton="card"
      headerActions={
        <div className="flex flex-wrap gap-2" role="group" aria-label="Khoảng thời gian">
          {DAY_OPTIONS.map((d) => (
            <Button key={d} size="sm" variant={days === d ? "default" : "outline"} onClick={() => setDays(d)}>
              {d} ngày
            </Button>
          ))}
        </div>
      }
    >
      {overviewQuery.data && (
        <div className="space-y-6">
          {overviewQuery.data.payosMock && (
            <div className="flex gap-3 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              <p>PayOS đang chạy mock — doanh thu “thật” có thể gồm giao dịch giả lập nếu link id bắt đầu bằng mock-.</p>
            </div>
          )}

          <StatCardGrid>
            <StatCard
              label="Doanh thu thật"
              value={formatPrice(overviewQuery.data.totalLiveRevenueVnd)}
              sub={`Ghi nhận ${formatPrice(overviewQuery.data.totalRecordedRevenueVnd)}`}
              icon={<Wallet className="h-5 w-5" />}
              tone="emerald"
            />
            <StatCard
              label="Giao dịch PAID"
              value={overviewQuery.data.totalPaidTransactions}
              sub={`${overviewQuery.data.pendingOrders} đang chờ · ${overviewQuery.data.closedUnpaidOrders} đóng chưa thu`}
              icon={<Receipt className="h-5 w-5" />}
              tone="sky"
            />
            <StatCard
              label="Premium"
              value={formatPrice(overviewQuery.data.consumer.liveRevenueVnd)}
              sub={`${overviewQuery.data.consumer.activeSubscriptions} thuê bao · ${overviewQuery.data.consumer.payingParties} khách trả`}
              icon={<UserRound className="h-5 w-5" />}
              tone="violet"
            />
            <StatCard
              label="Brand Plus"
              value={formatPrice(overviewQuery.data.brand.liveRevenueVnd)}
              sub={`${overviewQuery.data.brand.activeSubscriptions} brand · ${overviewQuery.data.brand.payingParties} brand trả`}
              icon={<Building2 className="h-5 w-5" />}
              tone="amber"
            />
          </StatCardGrid>

          <div className={portalCardClass + " flex flex-wrap items-center justify-between gap-3 p-4 text-sm text-muted-foreground"}>
            <div className="flex items-start gap-3">
              <Scale className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
              <p>Đối soát PayOS chạy khi mở tab tương ứng — không gọi PayOS khi xem KPI/giao dịch.</p>
            </div>
            <Button size="sm" variant="outline" asChild>
              <Link href="/admin/billing/reconcile">Mở đối soát đầy đủ</Link>
            </Button>
          </div>

          <Tabs value={tab} onValueChange={setTab}>
            <TabsList>
              <TabsTrigger value="orders">Giao dịch</TabsTrigger>
              <TabsTrigger value="subscriptions">Thuê bao</TabsTrigger>
              <TabsTrigger value="reconcile">Đối soát nhanh</TabsTrigger>
            </TabsList>

            <TabsContent value="orders" className="space-y-4">
              <OrdersToolbar
                audience={audience}
                status={status}
                q={q}
                onAudience={setAudience}
                onStatus={setStatus}
                onQ={setQ}
                onSearch={() => setSearch(q.trim())}
                onExport={handleExport}
              />
              <OrdersTable
                rows={ordersQuery.data ?? []}
                activatingId={activateMutation.isPending ? activateMutation.variables?.orderId : null}
                onActivate={(row) =>
                  activateMutation.mutate({ audience: row.audience, orderId: row.orderId })
                }
              />
            </TabsContent>

            <TabsContent value="subscriptions">
              {subscriptionsQuery.isLoading ? (
                <p className="text-sm text-muted-foreground">Đang tải thuê bao…</p>
              ) : subscriptionsQuery.error ? (
                <p className="text-sm text-destructive">Không tải được thuê bao.</p>
              ) : (
                <SubscriptionsTable rows={subscriptionsQuery.data ?? []} />
              )}
            </TabsContent>

            <TabsContent value="reconcile" className="space-y-4">
              <p className="text-sm text-muted-foreground">
                Ưu tiên xử lý <strong>PayOS PAID, DB chưa kích hoạt</strong> bằng nút Kích hoạt.
              </p>
              {reconcileQuery.isLoading ? (
                <p className="text-sm text-muted-foreground">Đang đối soát với PayOS…</p>
              ) : reconcileQuery.error ? (
                <p className="text-sm text-destructive">Không đối soát được PayOS.</p>
              ) : (
                <BillingReconcileTable
                  rows={reconcileQuery.data ?? []}
                  activatingId={activateMutation.isPending ? activateMutation.variables?.orderId : null}
                  onActivate={activateFromReconcile}
                />
              )}
            </TabsContent>
          </Tabs>
        </div>
      )}
    </PortalAdminPage>
  );
}

function OrdersToolbar({
  audience,
  status,
  q,
  onAudience,
  onStatus,
  onQ,
  onSearch,
  onExport,
}: {
  audience: string;
  status: string;
  q: string;
  onAudience: (v: string) => void;
  onStatus: (v: string) => void;
  onQ: (v: string) => void;
  onSearch: () => void;
  onExport: () => void;
}) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <select
        className="h-9 rounded-md border border-input bg-background px-3 text-sm"
        value={audience}
        onChange={(e) => onAudience(e.target.value)}
        aria-label="Đối tượng"
      >
        <option value="ALL">Tất cả đối tượng</option>
        <option value="CONSUMER">Premium (user)</option>
        <option value="BRAND">Brand Plus</option>
      </select>
      <select
        className="h-9 rounded-md border border-input bg-background px-3 text-sm"
        value={status}
        onChange={(e) => onStatus(e.target.value)}
        aria-label="Trạng thái"
      >
        <option value="ALL">Mọi trạng thái</option>
        <option value="PAID">Đã thanh toán</option>
        <option value="PENDING">Chờ thanh toán</option>
        <option value="CLOSED_UNPAID">Đóng chưa thu</option>
        <option value="FAILED">Thất bại</option>
        <option value="CANCELLED">Đã hủy</option>
        <option value="EXPIRED">Hết hạn</option>
      </select>
      <div className="flex min-w-[220px] flex-1 items-center gap-2">
        <Input
          value={q}
          onChange={(e) => onQ(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && onSearch()}
          placeholder="Tìm email, brand, mã PayOS…"
          aria-label="Tìm giao dịch"
        />
        <Button size="sm" variant="outline" onClick={onSearch} aria-label="Tìm kiếm">
          <Search className="h-4 w-4" />
        </Button>
      </div>
      <Button size="sm" variant="outline" onClick={onExport}>
        <Download className="mr-1.5 h-4 w-4" />
        Xuất CSV
      </Button>
    </div>
  );
}

function OrdersTable({
  rows,
  activatingId,
  onActivate,
}: {
  rows: CommerceOrderRow[];
  activatingId?: string | null;
  onActivate: (row: CommerceOrderRow) => void;
}) {
  if (rows.length === 0) {
    return <p className="text-sm text-muted-foreground">Không có giao dịch khớp bộ lọc.</p>;
  }
  return (
    <div className={portalCardClass + " overflow-hidden p-0"}>
      <PortalDataTable>
        <PortalDataTableHead>
          <tr>
            <th className={portalTableThClass}>Đối tượng</th>
            <th className={portalTableThClass}>Khách / Brand</th>
            <th className={portalTableThClass}>Gói</th>
            <th className={portalTableThClass}>Số tiền</th>
            <th className={portalTableThClass}>Trạng thái</th>
            <th className={portalTableThClass}>PayOS</th>
            <th className={portalTableThClass}>Thời gian</th>
            <th className={portalTableThClass}>
              <span className="sr-only">Thao tác</span>
            </th>
          </tr>
        </PortalDataTableHead>
        <PortalDataTableBody>
          {rows.map((row) => (
            <tr key={`${row.audience}-${row.orderId}`}>
              <td className={portalTableTdClass}>{audienceLabel(row.audience)}</td>
              <td className={portalTableTdClass}>
                <div className="min-w-0">
                  <p className="truncate font-medium">{row.partyName || "—"}</p>
                  <p className="truncate text-xs text-muted-foreground">{row.partyEmail || "—"}</p>
                </div>
              </td>
              <td className={portalTableTdClass}>
                <div>
                  <p>{row.planName || "—"}</p>
                  {row.voucherCode ? (
                    <p className="text-xs text-muted-foreground">
                      Voucher {row.voucherCode}
                      {row.discountPercent != null ? ` (−${row.discountPercent}%)` : ""}
                    </p>
                  ) : null}
                </div>
              </td>
              <td className={portalTableTdClass + " tabular-nums"}>
                {formatPrice(row.amountVnd)}
                {row.mock ? (
                  <Badge className="ml-2" variant="warning">
                    Giả lập
                  </Badge>
                ) : null}
              </td>
              <td className={portalTableTdClass}>
                <Badge variant={statusVariant(row.status)}>{STATUS_LABELS[row.status] ?? row.status}</Badge>
              </td>
              <td className={portalTableTdClass + " font-mono text-xs"}>{row.payosOrderCode}</td>
              <td className={portalTableTdClass + " text-xs text-muted-foreground"}>
                <div>Tạo: {formatApiDate(row.createdAt)}</div>
                <div>TT: {row.paidAt ? formatApiDate(row.paidAt) : "—"}</div>
              </td>
              <td className={portalTableTdClass}>
                {row.status === "PENDING" ? (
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

function SubscriptionsTable({ rows }: { rows: CommerceSubscriptionRow[] }) {
  if (rows.length === 0) {
    return <p className="text-sm text-muted-foreground">Chưa có thuê bao ghi nhận.</p>;
  }
  return (
    <div className={portalCardClass + " overflow-hidden p-0"}>
      <PortalDataTable>
        <PortalDataTableHead>
          <tr>
            <th className={portalTableThClass}>Đối tượng</th>
            <th className={portalTableThClass}>Khách / Brand</th>
            <th className={portalTableThClass}>Gói</th>
            <th className={portalTableThClass}>Trạng thái</th>
            <th className={portalTableThClass}>Bắt đầu</th>
            <th className={portalTableThClass}>Hết hạn</th>
          </tr>
        </PortalDataTableHead>
        <PortalDataTableBody>
          {rows.map((row) => (
            <tr key={`${row.audience}-${row.partyId}`}>
              <td className={portalTableTdClass}>{audienceLabel(row.audience)}</td>
              <td className={portalTableTdClass}>
                <p className="font-medium">{row.partyName || "—"}</p>
                <p className="text-xs text-muted-foreground">{row.partyEmail || "—"}</p>
              </td>
              <td className={portalTableTdClass}>{row.planName || "—"}</td>
              <td className={portalTableTdClass}>
                <Badge variant={statusVariant(row.status)}>{row.active ? "Đang hiệu lực" : row.status}</Badge>
              </td>
              <td className={portalTableTdClass}>{formatApiDate(row.startsAt)}</td>
              <td className={portalTableTdClass}>{formatApiDate(row.endsAt)}</td>
            </tr>
          ))}
        </PortalDataTableBody>
      </PortalDataTable>
    </div>
  );
}
