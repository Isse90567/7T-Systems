"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AuthCard, AuthForm, AuthNotice, PasswordInput } from "@/components/auth";
import { Input } from "@/components/ui/input";
import { AlertCircle } from "lucide-react";
import { supabase, supabaseConfigured } from "@/lib/supabase";
import { useAuthStore } from "@/stores/auth-store";

function safeNext(value: string | null): string {
  return value && value.startsWith("/") && !value.startsWith("//") ? value : "/dashboard";
}

export default function LoginPage() {
  const router = useRouter();
  const setSession = useAuthStore((state) => state.setSession);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [next, setNext] = useState("/dashboard");
  const [resetSuccess, setResetSuccess] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setNext(safeNext(params.get("next")));
    setResetSuccess(params.get("reset") === "success");
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!supabase) return;
    setError("");
    setLoading(true);
    const { data, error: signInError } = await supabase.auth.signInWithPassword({ email, password });
    setLoading(false);
    if (signInError || !data.session) {
      setError(signInError?.message ?? "Sign in failed. Please check your credentials.");
      return;
    }
    setSession({
      access_token: data.session.access_token,
      refresh_token: data.session.refresh_token,
      expires_at: data.session.expires_at,
      user: { id: data.session.user.id, email: data.session.user.email ?? email },
    });
    router.push(next);
    router.refresh();
  }

  return (
    <AuthCard
      title="Sign in"
      description="Use your 7T email and password to access your automated trading workspace."
      footer={
        <p>
          New to 7T?{" "}
          <a href="/signup" className="font-medium text-foreground hover:underline">
            Create an account
          </a>
        </p>
      }
    >
      {!supabaseConfigured ? (
        <AuthNotice tone="error">
          <span className="flex items-start gap-2">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            Authentication is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY and restart
            the app.
          </span>
        </AuthNotice>
      ) : null}
      {resetSuccess ? (
        <AuthNotice tone="success">Your password was reset successfully. Sign in with your new password.</AuthNotice>
      ) : null}
      {error ? <AuthNotice tone="error">{error}</AuthNotice> : null}
      <AuthForm onSubmit={(event) => void handleSubmit(event)} submitLabel="Sign in" loading={loading} disabled={!supabaseConfigured}>
        <label className="block space-y-2 text-sm" htmlFor="email">
          <span className="font-medium">Email</span>
          <Input
            id="email"
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </label>
        <label className="block space-y-2 text-sm" htmlFor="password">
          <span className="flex items-center justify-between font-medium">
            Password
            <a href="/forgot-password" className="text-xs font-normal text-muted-foreground hover:text-foreground hover:underline">
              Forgot password?
            </a>
          </span>
          <PasswordInput id="password" value={password} onChange={setPassword} />
        </label>
      </AuthForm>
    </AuthCard>
  );
}
