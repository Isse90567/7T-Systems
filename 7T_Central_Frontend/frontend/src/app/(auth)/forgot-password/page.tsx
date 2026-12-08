"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { AuthCard, AuthForm, AuthNotice } from "@/components/auth";
import { Input } from "@/components/ui/input";
import { supabase } from "@/lib/supabase";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setNotice(null);
    if (!supabase) {
      setError("Authentication is not configured. Please contact support.");
      return;
    }
    setLoading(true);
    const redirectTo = `${window.location.origin}/reset-password`;
    const { error: resetError } = await supabase.auth.resetPasswordForEmail(email, { redirectTo });
    setLoading(false);
    if (resetError) {
      setError(resetError.message);
      return;
    }
    setNotice("If an account exists for that email, a password reset link has been sent.");
  }

  return (
    <AuthCard
      title="Reset your password"
      description="We will email you a secure link to set a new password."
      footer={
        <p>
          Remembered it?{" "}
          <Link href="/login" className="text-foreground hover:underline">
            Back to sign in
          </Link>
        </p>
      }
    >
      {error ? <AuthNotice tone="error">{error}</AuthNotice> : null}
      {notice ? <AuthNotice tone="success">{notice}</AuthNotice> : null}
      <AuthForm onSubmit={handleSubmit} submitLabel="Send reset link" loading={loading}>
        <div className="space-y-1.5">
          <label htmlFor="email" className="text-sm font-medium">Email</label>
          <Input id="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </div>
      </AuthForm>
    </AuthCard>
  );
}
