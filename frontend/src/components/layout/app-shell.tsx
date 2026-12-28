"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  LayoutGrid,
  FolderOpen,
  FilePlus2,
  Calculator,
  BookOpen,
  Bot,
  MessageSquareWarning,
  Settings,
  ShieldCheck,
  GitCompareArrows,
  BarChart3,
  Scale,
  Building2,
  ShieldAlert,
  Search,
  Bell,
  Sun,
  Moon,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { useTheme } from "@/lib/theme";
import type { User } from "@/lib/types";
import { cn } from "@/lib/format";

const RAIL_MAIN = [
  { href: "/overview", label: "Dashboard", icon: LayoutGrid },
  { href: "/bills", label: "My Bills", icon: FolderOpen },
  { href: "/scan", label: "Scan Bill", icon: FilePlus2 },
  { href: "/calculator", label: "GST Calculator", icon: Calculator },
  { href: "/rules", label: "Tax Rules", icon: BookOpen },
  { href: "/assistant", label: "AI Assistant", icon: Bot },
];

const RAIL_SECONDARY = [
  { href: "/gstin", label: "GSTIN Check", icon: ShieldCheck },
  { href: "/compare", label: "Compare Bills", icon: GitCompareArrows },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/tax-intelligence", label: "Coverage", icon: Scale },
  { href: "/business", label: "Business", icon: Building2 },
  { href: "/admin", label: "Admin", icon: ShieldAlert, roles: ["admin", "tax_reviewer"] },
];

const RAIL_BOTTOM = [
  { href: "/complaints", label: "Complaints & Support", icon: MessageSquareWarning },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const qc = useQueryClient();
  const { lang, setLang } = useI18n();
  const { theme, toggleTheme } = useTheme();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [notifOpen, setNotifOpen] = useState(false);

  const { data: user, isLoading, isFetching, isError } = useQuery<User>({
    queryKey: ["me"],
    queryFn: () => apiFetch<User>("/auth/me"),
    retry: false,
  });

  const { data: notifications = [] } = useQuery<
    Array<{ id: string; title: string; message: string; is_read: boolean; link_url?: string | null }>
  >({
    queryKey: ["notifications"],
    queryFn: () => apiFetch("/notifications"),
    enabled: !!user,
  });

  useEffect(() => {
    if (!isLoading && !isFetching && isError && !user) {
      const publicTools = ["/calculator", "/gstin", "/rules", "/tax-intelligence"];
      if (!publicTools.some((p) => pathname.startsWith(p))) {
        router.replace(`/login?next=${encodeURIComponent(pathname)}`);
      }
    }
  }, [isLoading, isFetching, isError, user, pathname, router]);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const handleSignOut = async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } finally {
      qc.clear();
      router.push("/login");
    }
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    router.push(`/bills?search=${encodeURIComponent(searchQuery.trim())}`);
  };

  const visibleSecondary = RAIL_SECONDARY.filter((item) => !item.roles || (user && item.roles.includes(user.role)));

  const isRouteActive = (href: string) =>
    pathname === href || (href !== "/overview" && pathname.startsWith(href + "/"));

  const renderRailIcon = (
    item: { href: string; label: string; icon: React.ComponentType<{ className?: string }> },
    showLabel = false
  ) => {
    const Icon = item.icon;
    const active = isRouteActive(item.href);
    return (
      <Link
        key={item.href}
        href={item.href}
        title={item.label}
        aria-label={item.label}
        onClick={() => setMobileOpen(false)}
        className={cn(
          "group relative flex items-center transition-colors",
          showLabel ? "gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium w-full" : "justify-center h-11 w-11 rounded-2xl mx-auto",
          active
            ? "bg-[#FFE07D] text-[#1F1F1F]"
            : "text-zinc-300 hover:bg-white/10 hover:text-white"
        )}
      >
        <Icon className="h-[19px] w-[19px] shrink-0" />
        {showLabel && <span>{item.label}</span>}
      </Link>
    );
  };

  const handleHandle = user?.email ? `@${user.email.split("@")[0]}` : "@guest";

  return (
    <div className="min-h-screen w-full flex bg-[var(--rail-bg)]">
      {/* Slim Icon Sidebar Rail (Desktop) */}
      <aside
        aria-label="Primary navigation"
        className="hidden md:flex w-[74px] shrink-0 flex-col items-center justify-between py-6 px-2 sticky top-0 h-screen"
      >
          <div className="flex flex-col items-center gap-2 w-full">
            {RAIL_MAIN.map((item) => renderRailIcon(item))}
            <div className="w-7 h-px bg-white/10 my-1.5" />
            {visibleSecondary.slice(0, 3).map((item) => renderRailIcon(item))}
          </div>

          <div className="flex flex-col items-center gap-2 w-full">
            {RAIL_BOTTOM.map((item) => renderRailIcon(item))}
            {user && (
              <button
                onClick={handleSignOut}
                title="Sign out"
                aria-label="Sign out"
                className="flex items-center justify-center h-11 w-11 rounded-2xl text-zinc-400 hover:bg-white/10 hover:text-white cursor-pointer mt-2"
              >
                <LogOut className="h-[19px] w-[19px]" />
              </button>
            )}
          </div>
        </aside>

        {/* Mobile Slide-Out Drawer */}
        {mobileOpen && (
          <div className="fixed inset-0 z-50 md:hidden flex">
            <div className="fixed inset-0 bg-black/50" onClick={() => setMobileOpen(false)} />
            <aside className="relative z-10 w-[260px] max-w-[82vw] h-full bg-[var(--rail-bg)] p-4 flex flex-col justify-between overflow-y-auto">
              <div className="space-y-1">
                <div className="flex items-center justify-between px-2 pb-4 mb-2 border-b border-white/10">
                  <span className="text-base font-bold text-[#FFE07D]">TaxLens AI</span>
                  <button onClick={() => setMobileOpen(false)} aria-label="Close menu" className="text-zinc-300 p-1">
                    <X className="h-5 w-5" />
                  </button>
                </div>
                {RAIL_MAIN.map((item) => renderRailIcon(item, true))}
                <div className="border-t border-white/10 my-2 pt-2 space-y-1">
                  {visibleSecondary.map((item) => renderRailIcon(item, true))}
                </div>
                <div className="border-t border-white/10 my-2 pt-2 space-y-1">
                  {RAIL_BOTTOM.map((item) => renderRailIcon(item, true))}
                </div>
              </div>
              {user && (
                <button
                  onClick={handleSignOut}
                  className="flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium text-zinc-300 hover:bg-white/10 w-full mt-4"
                >
                  <LogOut className="h-[18px] w-[18px]" /> Sign out
                </button>
              )}
            </aside>
          </div>
        )}

        {/* Full-Height White Main Sheet */}
        <div className="flex-1 bg-[var(--background)] flex flex-col min-w-0 min-h-screen overflow-x-hidden">
          {/* Top Greeting + Search + Profile Header */}
          <header className="w-full max-w-[1380px] mx-auto flex flex-wrap items-center justify-between gap-4 px-5 sm:px-8 pt-6 pb-4">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMobileOpen(true)}
                aria-label="Open menu"
                className="md:hidden h-9 w-9 flex items-center justify-center rounded-xl border-[1.5px] border-[var(--border)] text-[var(--foreground)]"
              >
                <Menu className="h-4 w-4" />
              </button>
              <Link href="/overview" className="text-sm sm:text-[15px] text-[var(--foreground-muted)] font-medium">
                Welcome to{" "}
                <span className="font-bold text-[#F26444]">TaxLens AI</span>
              </Link>
            </div>

            <div className="flex items-center gap-2.5 sm:gap-3.5 ml-auto">
              {/* Bordered Search Input with Coral Square Button */}
              <form
                onSubmit={handleSearch}
                className="hidden sm:flex items-center h-10 w-[230px] lg:w-[270px] rounded-xl border-[1.5px] border-[var(--border)] bg-[var(--surface)] pl-3.5 pr-1 focus-within:ring-2 focus-within:ring-[#F26444]"
              >
                <input
                  type="search"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search"
                  aria-label="Search bills"
                  className="flex-1 bg-transparent text-sm text-[var(--foreground)] placeholder:text-[var(--foreground-muted)] focus:outline-none min-w-0"
                />
                <button
                  type="submit"
                  aria-label="Submit search"
                  className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#F26444] text-white hover:bg-[#E15233] cursor-pointer"
                >
                  <Search className="h-4 w-4" />
                </button>
              </form>

              {/* Notification Circle */}
              {user && (
                <div className="relative">
                  <button
                    onClick={() => setNotifOpen((v) => !v)}
                    aria-label="Notifications"
                    className="relative flex h-10 w-10 items-center justify-center rounded-full border-[1.5px] border-[var(--border)] bg-[var(--surface)] text-[var(--foreground)] hover:bg-[var(--surface-muted)] cursor-pointer"
                  >
                    <Bell className="h-4 w-4" />
                    {unreadCount > 0 && (
                      <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-[#F26444]" />
                    )}
                  </button>
                  {notifOpen && (
                    <div className="absolute right-0 mt-2 w-72 rounded-2xl border-[1.5px] border-[var(--border)] bg-[var(--surface)] p-3 z-40">
                      <div className="mb-2 flex items-center justify-between text-xs font-bold">
                        <span>Alerts ({unreadCount})</span>
                        <button onClick={() => setNotifOpen(false)} className="text-[var(--foreground-muted)] cursor-pointer">Close</button>
                      </div>
                      <div className="max-h-60 overflow-y-auto space-y-2">
                        {notifications.length === 0 ? (
                          <p className="text-xs text-[var(--foreground-muted)] py-3 text-center">No alerts yet.</p>
                        ) : (
                          notifications.slice(0, 6).map((n) => (
                            <Link
                              key={n.id}
                              href={n.link_url || "/overview"}
                              onClick={async () => {
                                setNotifOpen(false);
                                if (!n.is_read) {
                                  await apiFetch(`/notifications/${n.id}/read`, { method: "POST" }).catch(() => {});
                                  qc.invalidateQueries({ queryKey: ["notifications"] });
                                }
                              }}
                              className="block rounded-xl border border-[var(--border-subtle)] p-2.5 text-xs hover:bg-[var(--surface-muted)]"
                            >
                              <p className="font-semibold">{n.title}</p>
                              <p className="text-[var(--foreground-muted)] mt-0.5">{n.message}</p>
                            </Link>
                          ))
                        )}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Subtle HI/EN + Theme Toggles */}
              <button
                onClick={() => setLang(lang === "en" ? "hi" : "en")}
                title="Switch English / Hindi"
                className="hidden lg:inline-flex h-10 px-2.5 items-center justify-center rounded-full border-[1.5px] border-[var(--border-subtle)] text-[11px] font-bold text-[var(--foreground-muted)] hover:bg-[var(--surface-muted)] cursor-pointer"
              >
                {lang === "en" ? "HI" : "EN"}
              </button>
              <button
                onClick={toggleTheme}
                aria-label="Toggle theme"
                className="flex h-10 w-10 items-center justify-center rounded-full border-[1.5px] border-[var(--border-subtle)] text-[var(--foreground-muted)] hover:bg-[var(--surface-muted)] cursor-pointer"
              >
                {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </button>

              {/* Profile Chip */}
              {user ? (
                <Link href="/settings" className="hidden sm:flex items-center gap-2.5 pl-1">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border-[1.5px] border-[var(--border)] bg-[#D8BFFF] text-sm font-bold text-[#1F1F1F]">
                    {user.full_name.slice(0, 1).toUpperCase()}
                  </div>
                  <div className="hidden xl:block leading-tight">
                    <p className="text-xs font-bold text-[var(--foreground)]">{user.full_name}</p>
                    <p className="text-[11px] text-[var(--foreground-muted)]">{handleHandle}</p>
                  </div>
                </Link>
              ) : (
                <Link
                  href="/login"
                  className="inline-flex h-10 items-center rounded-xl bg-[#1F1F1F] px-4 text-xs font-semibold text-white hover:bg-[#333333]"
                >
                  Sign in
                </Link>
              )}
            </div>
          </header>

          <main className="flex-1 px-5 sm:px-8 pb-8 pt-2 overflow-y-auto">
            <div className="w-full max-w-[1380px] mx-auto">{children}</div>
          </main>
        </div>
      </div>
  );
}
