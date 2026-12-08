"use client";

import { useEffect, useState, type ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { Session } from "@supabase/supabase-js";
import { supabase } from "@/lib/supabase";
import { useAuthStore, type AuthSession } from "@/stores/auth-store";

function fromSupabaseSession(session: Session | null): AuthSession | null {
  if (!session) return null;
  return {
    access_token: session.access_token,
    refresh_token: session.refresh_token,
    expires_at: session.expires_at,
    user: {
      id: session.user.id,
      email: session.user.email ?? "",
      user_metadata: session.user.user_metadata ?? {},
    },
  };
}

function AuthSync() {
  const setSession = useAuthStore((state) => state.setSession);
  const setReady = useAuthStore((state) => state.setReady);

  useEffect(() => {
    if (!supabase) {
      setReady(true);
      return;
    }
    let active = true;
    void supabase.auth.getSession().then(({ data }) => {
      if (!active) return;
      setSession(fromSupabaseSession(data.session));
      setReady(true);
    });
    const { data: auth } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(fromSupabaseSession(session));
      setReady(true);
    });
    return () => {
      active = false;
      auth.subscription.unsubscribe();
    };
  }, [setSession, setReady]);

  return null;
}

export function Providers({ children }: { children: ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { staleTime: 10_000, refetchOnWindowFocus: false, retry: 1 },
        },
      }),
  );

  return (
    <QueryClientProvider client={queryClient}>
      <AuthSync />
      {children}
    </QueryClientProvider>
  );
}
