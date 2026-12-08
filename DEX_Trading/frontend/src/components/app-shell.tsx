"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import {
  Activity,
  Bell,
  Bot,
  Compass,
  LayoutDashboard,
  LogOut,
  Wallet,
} from "lucide-react";
import { BrandMark } from "@/components/marketing";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { supabase } from "@/lib/supabase";
import { useAuthStore } from "@/stores/auth-store";
import { useTradingEvents } from "@/features/trading/hooks";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/discovery", label: "Token Discovery", icon: Compass },
  { href: "/purchased", label: "Purchased Tokens", icon: Activity },
  { href: "/wallet", label: "Wallet", icon: Wallet },
  { href: "/trading-bot", label: "Trading Bot", icon: Bot },
  { href: "/notifications", label: "Notifications", icon: Bell },
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const clear = useAuthStore((state) => state.clear);
  useTradingEvents();

  async function signOut() {
    if (supabase) await supabase.auth.signOut();
    clear();
    router.replace("/login");
  }

  return (
    <div className="min-h-screen bg-background lg:grid lg:grid-cols-[240px_1fr]">
      <aside className="border-b border-border bg-card/60 lg:min-h-screen lg:border-b-0 lg:border-r">
        <div className="flex items-center justify-between p-4 lg:block">
          <BrandMark />
          <Button variant="ghost" size="sm" className="lg:hidden" onClick={() => void signOut()}>
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-2 pb-3 lg:mt-4 lg:flex-col lg:px-3">
          {NAV.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex shrink-0 items-center gap-2 rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-muted hover:text-foreground",
                  active && "bg-primary/10 text-primary",
                )}
              >
                <item.icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="hidden p-3 lg:block">
          <Button variant="outline" className="w-full justify-start" onClick={() => void signOut()}>
            <LogOut className="h-4 w-4" />
            Sign out
          </Button>
        </div>
      </aside>
      <main className="min-w-0 p-4 sm:p-6 lg:p-8">{children}</main>
    </div>
  );
}
