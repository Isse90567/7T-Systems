"use client";

import { useState, type FormEvent } from "react";
import { AlertCircle } from "lucide-react";
import { AuthCard, AuthForm, AuthNotice } from "@/components/auth";
import { Input } from "@/components/ui/input";
import { supabase, supabaseConfigured } from "@/lib/supabase";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!supabase) return;
    setError("");
    setNotice("");
    setLoading(true);
    const { error: resetError } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: `${window.location.origin}/reset-password`,
    });
    setLoading(false);
    if (resetError) {
      setError(resetError.message);
      return;
    }
    setNotice("If an account exists for this email, password reset instructions have been sent. Follow the link to choose a new password.");
  }

  return (
    <AuthCard
      title="Forgot password"
      description="Enter your account email to receive password reset instructions."
      footer={
        <p>
          <a href="/login" className="font-medium text-foreground hover:underline">
            Back to sign in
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
      <AuthForm onSubmit={(event) => void handleSubmit(event)} submitLabel="Send reset link" loading={loading} disabled={!supabaseConfigured}>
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
      </AuthForm>
    </AuthCard>
  );
}
