"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Sparkles, Search, Bookmark, Home, LogOut, Coins, MessageCircle } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { fitkenApi } from "@/services/fitken-api";
import { Button } from "@/components/ui/button";
import { NavScrollLink } from "@/components/layout/NavScrollLink";
import { NotificationBell } from "@/components/community/NotificationBell";
import { PortalMenuButton } from "@/components/layout/PortalSidebar";
import { openDiscoverSearch } from "@/lib/discover-search";
import { normalizeNavPath } from "@/lib/scroll-to-top";
import {
  getPortalHomeHref,
  getPortalKind,
  getPortalLoginHref,
  isPortalAppRoute,
  isPortalAuthRoute,
} from "@/lib/portal-nav";
import { useAuthStore } from "@/stores/auth-store";
import { isJwtExpired } from "@/lib/jwt-expiry";
import { cn } from "@/lib/utils";
import { consumerShellMaxWidthClass, portalShellMaxWidthClass } from "@/lib/design-tokens";
import { isCompactHeader } from "@/lib/mobile-chrome";

const navLinks = [
  { href: "/discover", label: "Khám phá" },
  { href: "/try-on", label: "Thử mặc AI" },
  { href: "/wardrobe", label: "Tủ đồ" },
  { href: "/saved-outfits", label: "Đã lưu" },
  { href: "/rewards", label: "Nhận thưởng" },
];

const navIconButtonClass =
  "inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-muted-foreground transition-colors hover:bg-muted hover:text-foreground";

const navPillClass =
  "shrink-0 rounded-full px-3 py-2 text-sm font-medium transition-all duration-300 sm:px-4";

function NavQuickSaved({ className }: { className?: string }) {
  const pathname = usePathname() ?? "/";
  const active =
    pathname === "/saved-outfits" || pathname.startsWith("/saved-outfits/");

  return (
    <NavScrollLink
      href="/saved-outfits"
      className={cn(
        navIconButtonClass,
        active && "bg-primary/10 text-primary hover:bg-primary/15 hover:text-primary",
        className,
      )}
      aria-label="Đã lưu"
      title="Đã lưu"
    >
      <Bookmark className="h-[18px] w-[18px]" aria-hidden="true" />
    </NavScrollLink>
  );
}

function NavQuickMessages({ className }: { className?: string }) {
  const pathname = usePathname() ?? "/";
  const active = pathname === "/messages" || pathname.startsWith("/messages/");

  return (
    <NavScrollLink
      href="/messages"
      className={cn(
        navIconButtonClass,
        active && "bg-primary/10 text-primary hover:bg-primary/15 hover:text-primary",
        className,
      )}
      aria-label="Tin nhắn shop"
      title="Tin nhắn shop"
    >
      <MessageCircle className="h-[18px] w-[18px]" aria-hidden="true" />
    </NavScrollLink>
  );
}

function NavQuickSearch({ className }: { className?: string }) {
  const pathname = usePathname() ?? "/";

  return (
    <Link
      href="/discover#discover-search"
      onClick={(e) => {
        if (normalizeNavPath(pathname) === "/discover") {
          e.preventDefault();
          openDiscoverSearch("auto");
        }
      }}
      className={cn(navIconButtonClass, className)}
      aria-label="Tìm kiếm nhanh"
      title="Tìm kiếm nhanh"
    >
      <Search className="h-[18px] w-[18px]" aria-hidden="true" />
    </Link>
  );
}

function PortalBrandMark({
  href,
  kind,
  showMenu,
}: {
  href: string;
  kind: "admin" | "brand";
  showMenu?: boolean;
}) {
  return (
    <>
      {showMenu ? <PortalMenuButton /> : null}
      <NavScrollLink
        href={href}
        className="group flex min-w-0 flex-1 items-center gap-2 font-display font-bold text-foreground sm:flex-none sm:gap-2.5"
      >
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl gradient-ai text-white shadow-md transition-transform duration-300 group-hover:scale-105">
          <Sparkles className="h-4 w-4" />
        </span>
        <span className="flex min-w-0 flex-col leading-tight">
          <span className="truncate tracking-tight">FitMe AI</span>
          <span className="truncate text-[11px] font-medium text-primary">
            {kind === "admin" ? "Cổng quản trị" : "Cổng thương hiệu"}
          </span>
        </span>
      </NavScrollLink>
    </>
  );
}

/** Minimal chrome for portal sign-in / onboarding — no consumer shopping nav. */
function PortalAuthHeader() {
  const pathname = usePathname() ?? "/";
  const kind = getPortalKind(pathname);
  const portalHome = getPortalHomeHref(pathname);

  return (
    <header className="glass-nav sticky top-0 z-40 border-b border-border/50 bg-white">
      <div className={cn("mx-auto flex h-16 w-full items-center gap-2 px-4 sm:gap-3 sm:px-6", portalShellMaxWidthClass)}>
        <PortalBrandMark href={portalHome} kind={kind} />
        <div className="ml-auto">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/">
              <Home className="mr-1.5 h-4 w-4" />
              Cửa hàng
            </Link>
          </Button>
        </div>
      </div>
    </header>
  );
}

function PortalHeader() {
  const pathname = usePathname() ?? "/";
  const router = useRouter();
  const logout = useAuthStore((s) => s.logout);
  const portalHome = getPortalHomeHref(pathname);
  const loginHref = getPortalLoginHref(pathname);
  const kind = getPortalKind(pathname);

  const handleLogout = async () => {
    await logout();
    router.push(loginHref);
  };

  return (
    <header className="glass-nav sticky top-0 z-40 border-b border-border/50 bg-white">
      <div className={cn("mx-auto flex h-16 w-full items-center gap-2 px-4 sm:gap-3 sm:px-6", portalShellMaxWidthClass)}>
        <PortalBrandMark href={portalHome} kind={kind} showMenu />

        <div className="ml-auto flex shrink-0 items-center gap-1 sm:gap-2">
          <Button variant="ghost" size="sm" className="hidden sm:inline-flex" asChild>
            <Link href="/">
              <Home className="mr-1.5 h-4 w-4" />
              Cửa hàng
            </Link>
          </Button>
          <Button variant="outline" size="sm" onClick={handleLogout}>
            <LogOut className="mr-1.5 h-4 w-4 sm:mr-0" />
            <span className="hidden sm:inline">Đăng xuất</span>
          </Button>
        </div>
      </div>
    </header>
  );
}

export function Header() {
  const pathname = usePathname() ?? "/";
  const user = useAuthStore((s) => s.user);
  const accessToken = useAuthStore((s) => s.accessToken);
  // Treat clock-expired JWTs as guest so Login / Tư vấn AI stay usable.
  const isAuthed = !!accessToken && !isJwtExpired(accessToken);
  const compactMobile = isCompactHeader(pathname);

  const consumerAuthed = isAuthed && !isPortalAppRoute(pathname);

  const { data: wallet } = useQuery({
    queryKey: ["fitken-wallet"],
    queryFn: () => fitkenApi.getWallet(),
    enabled: consumerAuthed,
  });

  if (isPortalAppRoute(pathname)) {
    return <PortalHeader />;
  }
  if (isPortalAuthRoute(pathname)) {
    return <PortalAuthHeader />;
  }

  return (
    <header className="glass-nav sticky top-0 z-40 bg-white">
      <div className={cn("mx-auto flex h-16 w-full items-center justify-between px-4 sm:px-6", consumerShellMaxWidthClass)}>
        <NavScrollLink href="/" className="group flex items-center gap-2.5 font-display font-bold text-foreground">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl gradient-ai text-white shadow-md transition-transform duration-300 group-hover:scale-105">
            <Sparkles className="h-4 w-4" />
          </span>
          <span className="tracking-tight">FitMe AI</span>
        </NavScrollLink>

        <nav className="hidden items-center gap-1 md:flex">
          {navLinks.map((link) => {
            const active = pathname === link.href || pathname.startsWith(`${link.href}/`);
            return (
              <NavScrollLink
                key={link.href}
                href={link.href}
                className={cn(
                  navPillClass,
                  active
                    ? "bg-primary/10 text-primary shadow-sm ring-1 ring-primary/20"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
                )}
              >
                {link.label}
              </NavScrollLink>
            );
          })}
        </nav>

        <div className="hidden items-center gap-2 md:flex">
          <NavQuickSearch />
          <NavQuickMessages />
          {isAuthed ? (
            <>
              <NotificationBell />
              <Link href="/rewards" className="flex items-center gap-1.5 rounded-full bg-amber-100 px-3 py-1.5 text-sm font-medium text-amber-700 hover:bg-amber-200 transition-colors">
                <Coins className="h-4 w-4" />
                <span>{wallet?.balance ?? "–"}</span>
              </Link>
              <Button variant="outline" size="sm" asChild>
                <NavScrollLink href="/profile">{user?.fullName || "Hồ sơ"}</NavScrollLink>
              </Button>
            </>
          ) : (
            <>
              <Button variant="ghost" size="sm" asChild>
                <Link href="/auth/login">Đăng nhập</Link>
              </Button>
              <Button variant="ai" size="sm" asChild>
                <NavScrollLink href="/ai/start">Tư vấn AI</NavScrollLink>
              </Button>
            </>
          )}
        </div>

        {compactMobile ? (
          <div className="flex items-center gap-0.5 md:hidden">
            <NavQuickMessages />
            <NavQuickSaved />
            <NavQuickSearch />
          </div>
        ) : null}      </div>
    </header>
  );
}
