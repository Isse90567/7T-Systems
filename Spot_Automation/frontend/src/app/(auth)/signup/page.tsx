"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle } from "lucide-react";
import { AuthCard, AuthForm, AuthNotice, PasswordInput } from "@/components/auth";
import { Input } from "@/components/ui/input";
import { supabase, supabaseConfigured } from "@/lib/supabase";
import { useAuthStore } from "@/stores/auth-store";

export default function SignupPage() {
  const router = useRouter();
  const setSession = useAuthStore((state) => state.setSession);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!supabase) return;
    setError("");
    setNotice("");
    setLoading(true);
    const { data, error: signUpError } = await supabase.auth.signUp({
      email,
      password,
      options: {
        emailRedirectTo: `${window.location.origin}/dashboard`,
      },
    });
    setLoading(false);
    if (signUpError) {
      setError(signUpError.message);
      return;
    }
    if (data.session) {
      setSession({
        access_token: data.session.access_token,
        refresh_token: data.session.refresh_token,
        expires_at: data.session.expires_at,
        user: { id: data.session.user.id, email: data.session.user.email ?? email },
      });
      router.push("/dashboard");
      router.refresh();
      return;
    }
    setNotice(
      "Account created. If email verification is enabled, check your inbox and follow the verification link. After verification, you will be redirected to your dashboard.",
    );
  }

  return (
    <AuthCard
      title="Create your account"
      description="Start using the 7T automated spot trading workspace."
      footer={
        <p>
          Already have an account?{" "}
          <a href="/login" className="font-medium text-foreground hover:underline">
            Sign in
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
      {notice ? <AuthNotice tone="success">{notice}</AuthNotice> : null}
      {error ? <AuthNotice tone="error">{error}</AuthNotice> : null}
      <AuthForm onSubmit={(event) => void handleSubmit(event)} submitLabel="Create account" loading={loading} disabled={!supabaseConfigured}>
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
          <span className="font-medium">Password</span>
          <PasswordInput
            id="password"
            value={password}
            onChange={setPassword}
            placeholder="Create a password"
            autoComplete="new-password"
          />
          <span className="block text-xs text-muted-foreground">
            Use at least 6 characters. A longer, unique password is better.
          </span>
        </label>
      </AuthForm>
    </AuthCard>
  );
}
