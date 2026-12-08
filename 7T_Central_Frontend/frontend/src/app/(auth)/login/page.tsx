"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AuthCard, AuthForm, AuthNotice, PasswordInput } from "@/components/auth";
import { Input } from "@/components/ui/input";
import { supabase } from "@/lib/supabase";

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const next = searchParams.get("next") || "/dashboard";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!supabase) {
      setError("Authentication is not configured. Please contact support.");
      return;
    }
    setLoading(true);
    const { error: signInError } = await supabase.auth.signInWithPassword({ email, password });
    setLoading(false);
    if (signInError) {
      setError(signInError.message);
      return;
    }
    router.replace(next.startsWith("/") ? next : "/dashboard");
  }

  return (
    <AuthCard
      title="Sign in to 7T"
      description="Use your 7T account to access every product."
      footer={
        <div className="space-y-2">
          <p>
            New to 7T?{" "}
            <Link href="/signup" className="text-foreground hover:underline">
              Create an account
            </Link>
          </p>
          <p>
            <Link href="/forgot-password" className="hover:text-foreground">
              Forgot your password?
            </Link>
          </p>
        </div>
      }
    >
      {error ? <AuthNotice tone="error">{error}</AuthNotice> : null}
      <AuthForm onSubmit={handleSubmit} submitLabel="Sign in" loading={loading}>
        <div className="space-y-1.5">
          <label htmlFor="email" className="text-sm font-medium">Email</label>
          <Input id="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </div>
        <div className="space-y-1.5">
          <label htmlFor="password" className="text-sm font-medium">Password</label>
          <PasswordInput id="password" value={password} onChange={setPassword} autoComplete="current-password" />
        </div>
      </AuthForm>
    </AuthCard>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="text-sm text-muted-foreground">Loading…</div>}>
      <LoginForm />
    </Suspense>
  );
}
