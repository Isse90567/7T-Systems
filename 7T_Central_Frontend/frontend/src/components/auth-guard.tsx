"use client";

import { useEffect, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useAuthStore } from "@/stores/auth-store";

export function AuthGuard({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const session = useAuthStore((state) => state.session);
  const ready = useAuthStore((state) => state.ready);

  useEffect(() => {
    if (!ready) return;
    if (!session) {
      const next = encodeURIComponent(pathname);
      router.replace(`/login?next=${next}`);
    }
  }, [pathname, ready, router, session]);

  if (!ready || !session) {
    return (
      <div className="grid min-h-screen place-items-center bg-background px-4">
        <p className="text-sm text-muted-foreground">
          {ready ? "Redirecting to sign in…" : "Checking your session…"}
        </p>
      </div>
    );
  }

  return <>{children}</>;
}
