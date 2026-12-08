"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { AuthCard, AuthForm, AuthNotice, PasswordInput } from "@/components/auth";
import { supabase, supabaseConfigured } from "@/lib/supabase";
import { useAuthStore } from "@/stores/auth-store";

export default function ResetPasswordPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const clear = useAuthStore((state) => state.clear);
  const ready = useAuthStore((state) => state.ready);
  const session = useAuthStore((state) => state.session);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!supabase || !session) return;
    setError("");
    setLoading(true);
    const { error: updateError } = await supabase.auth.updateUser({ password });
    if (updateError) {
      setLoading(false);
      setError(updateError.message);
      return;
    }
    await supabase.auth.signOut();
    clear();
    queryClient.clear();
    setLoading(false);
    router.replace("/login?reset=success");
  }

  const footer = (
    <p>
      Need a new link?{" "}
      <a href="/forgot-password" className="font-medium text-foreground hover:underline">
        Request another reset email
      </a>
    </p>
  );

  if (!supabaseConfigured) {
    return (
      <AuthCard title="Reset password" description="Password reset is unavailable." footer={footer}>
        <AuthNotice tone="error">
          Authentication is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY and restart
          the app.
        </AuthNotice>
      </AuthCard>
    );
  }

  if (!ready) {
    return (
      <AuthCard title="Reset password" description="Checking your reset link…" footer={footer}>
        <p className="text-sm text-muted-foreground">Please wait while we verify your session.</p>
      </AuthCard>
    );
  }

  if (!session) {
    return (
      <AuthCard title="Reset password" description="This reset link cannot be used." footer={footer}>
        <AuthNotice tone="error">
          The password reset link is invalid or has expired. Request another reset email and try again.
        </AuthNotice>
      </AuthCard>
    );
  }

  return (
    <AuthCard
      title="Choose a new password"
      description="Set a new password for your 7T account."
      footer={footer}
    >
      {error ? <AuthNotice tone="error">{error}</AuthNotice> : null}
      <AuthForm onSubmit={(event) => void handleSubmit(event)} submitLabel="Update password" loading={loading}>
        <label className="block space-y-2 text-sm" htmlFor="password">
          <span className="font-medium">New password</span>
          <PasswordInput
            id="password"
            value={password}
            onChange={setPassword}
            placeholder="Enter a new password"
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
