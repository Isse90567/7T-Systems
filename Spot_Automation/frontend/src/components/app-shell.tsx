"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Bell,
  Bot,
  CreditCard,
  LayoutDashboard,
  LogOut,
  Menu,
  Server,
  Shield,
  TrendingUp,
  Users,
  X,
  type LucideIcon,
} from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { supabase } from "@/lib/supabase";
import { useAuthStore } from "@/stores/auth-store";
import { useUnreadCount } from "@/features/notifications/hooks";
import { cn } from "@/lib/utils";

interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
}

const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/trading", label: "Trading", icon: TrendingUp },
  { href: "/automation", label: "Automation", icon: Bot },
  { href: "/exchanges", label: "Exchanges", icon: Server },
  { href: "/subscriptions", label: "Subscriptions", icon: CreditCard },
  { href: "/notifications", label: "Notifications", icon: Bell },
  { href: "/users", label: "Users", icon: Users },
  { href: "/admin", label: "Admin", icon: Shield },
];

const ADMIN_HREFS = ["/dashboard", "/notifications", "/users", "/admin"];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [menuOpen, setMenuOpen] = useState(false);
  const session = useAuthStore((state) => state.session);
  const role = useAuthStore((state) => state.role);
  const clear = useAuthStore((state) => state.clear);
  const { data: unreadCount } = useUnreadCount(Boolean(session));

  if (pathname === "/login") return <>{children}</>;

  const visibleItems =
    role === "ADMIN" ? NAV_ITEMS.filter((item) => ADMIN_HREFS.includes(item.href)) : NAV_ITEMS.filter((item) => item.href !== "/admin");

  async function handleLogout() {
    if (supabase) await supabase.auth.signOut();
    clear();
    queryClient.clear();
    router.push("/login");
  }

  return (
    <div className="flex min-h-screen bg-background">
      {menuOpen ? (
        <button
          type="button"
          aria-label="Close navigation"
          className="fixed inset-0 z-30 bg-black/60 md:hidden"
          onClick={() => setMenuOpen(false)}
        />
      ) : null}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-border bg-card transition-transform md:static md:translate-x-0",
          menuOpen ? "translate-x-0" : "-translate-x-full",
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-border px-5">
          <div className="flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-primary" />
            <span className="font-semibold tracking-tight">7T</span>
          </div>
          <Button variant="ghost" size="icon" className="md:hidden" aria-label="Close menu" onClick={() => setMenuOpen(false)}>
            <X className="h-5 w-5" />
          </Button>
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {visibleItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <a
                key={item.href}
                href={item.href}
                onClick={() => setMenuOpen(false)}
                className={cn(
                  "flex items-center justify-between rounded-md px-3 py-2 text-sm transition-colors hover:bg-muted",
                  active ? "bg-primary/10 font-medium text-primary" : "text-muted-foreground",
                )}
              >
                <span className="flex items-center gap-3">
                  <Icon className="h-4 w-4" />
                  {item.label}
                </span>
                {item.href === "/notifications" && unreadCount ? (
                  <Badge variant="danger" className="px-1.5 py-0">
                    {unreadCount}
                  </Badge>
                ) : null}
              </a>
            );
          })}
        </nav>
        <div className="border-t border-border p-4">
          <div className="mb-3 truncate text-xs text-muted-foreground">{session?.user.email ?? "Not signed in"}</div>
          {role ? <Badge variant={role === "ADMIN" ? "warning" : "default"}>{role}</Badge> : null}
          {session ? (
            <Button variant="outline" size="sm" className="mt-3 w-full" onClick={() => void handleLogout()}>
              <LogOut className="h-4 w-4" />
              Log out
            </Button>
          ) : (
            <Button variant="outline" size="sm" className="mt-3 w-full" onClick={() => router.push("/login")}>
              Sign in
            </Button>
          )}
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 items-center gap-3 border-b border-border px-4 md:px-6">
          <Button variant="ghost" size="icon" className="md:hidden" aria-label="Open menu" onClick={() => setMenuOpen(true)}>
            <Menu className="h-5 w-5" />
          </Button>
          <span className="text-sm text-muted-foreground">Automated trading workspace</span>
          <Link
            href="/"
            className="ml-auto rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
          >
            Website
          </Link>
        </header>
        <main className="flex-1 p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}
